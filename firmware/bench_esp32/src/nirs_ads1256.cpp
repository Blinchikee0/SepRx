#include "nirs_ads1256.h"

namespace {
constexpr uint8_t CMD_WAKEUP = 0x00, CMD_RDATA = 0x01, CMD_SDATAC = 0x0F, CMD_SELFCAL = 0xF0,
                  CMD_SYNC = 0xFC, CMD_RESET = 0xFE;
constexpr uint8_t REG_STATUS = 0x00, REG_MUX = 0x01, REG_ADCON = 0x02, REG_DRATE = 0x03;
constexpr uint8_t DRATE_2000SPS = 0xB0;
constexpr uint8_t MUX_D1 = 0x08;   // AIN0 vs AINCOM  (detector 1, 15 mm)
constexpr uint8_t MUX_D2 = 0x18;   // AIN1 vs AINCOM  (detector 2, 30 mm)
constexpr uint32_t LED_SETTLE_US = 800;   // 8 time constants of the slower amplifier (30 mm: 10 MOhm x 10 pF = 100 us)
}  // namespace

void NirsFrontEnd::cmd_(uint8_t c) {
  digitalWrite(cs_, LOW);
  spi_->beginTransaction(set_);
  spi_->transfer(c);
  spi_->endTransaction();
  digitalWrite(cs_, HIGH);
}

void NirsFrontEnd::wreg_(uint8_t reg, uint8_t val) {
  digitalWrite(cs_, LOW);
  spi_->beginTransaction(set_);
  spi_->transfer(0x50 | reg);
  spi_->transfer(0x00);
  spi_->transfer(val);
  spi_->endTransaction();
  digitalWrite(cs_, HIGH);
  delayMicroseconds(10);
}

bool NirsFrontEnd::wait_drdy_(uint32_t timeout_us) {
  uint32_t t0 = micros();
  while (digitalRead(drdy_) == HIGH) {
    if (micros() - t0 > timeout_us) return false;
  }
  return true;
}

bool NirsFrontEnd::begin(SPIClass& spi, int cs, int drdy, int led760, int led850) {
  spi_ = &spi;
  cs_ = cs;
  drdy_ = drdy;
  led760_ = led760;
  led850_ = led850;
  pinMode(cs_, OUTPUT);
  digitalWrite(cs_, HIGH);
  pinMode(drdy_, INPUT);
  pinMode(led760_, OUTPUT);
  pinMode(led850_, OUTPUT);
  digitalWrite(led760_, LOW);
  digitalWrite(led850_, LOW);
  cmd_(CMD_RESET);
  delay(5);
  cmd_(CMD_SDATAC);
  wreg_(REG_STATUS, 0x06);        // auto-cal on, analog input buffer on
  wreg_(REG_ADCON, 0x00);         // PGA = 1, clock out off
  wreg_(REG_DRATE, DRATE_2000SPS);
  cmd_(CMD_SELFCAL);
  return wait_drdy_(200000);
}

int32_t NirsFrontEnd::read_channel_(uint8_t mux) {
  wreg_(REG_MUX, mux);
  cmd_(CMD_SYNC);
  delayMicroseconds(5);
  cmd_(CMD_WAKEUP);
  if (!wait_drdy_()) return INT32_MIN;
  digitalWrite(cs_, LOW);
  spi_->beginTransaction(set_);
  spi_->transfer(CMD_RDATA);
  delayMicroseconds(7);           // t6 >= 50 / f_clkin
  int32_t v = ((int32_t)spi_->transfer(0) << 16) | ((int32_t)spi_->transfer(0) << 8) | spi_->transfer(0);
  spi_->endTransaction();
  digitalWrite(cs_, HIGH);
  if (v & 0x800000) v |= 0xFF000000;  // sign-extend 24-bit
  return v;
}

NirsFrame NirsFrontEnd::read_frame(uint8_t n_avg) {
  // Average only conversions that completed. A timed-out conversion returns INT32_MIN and must not
  // reach the sum. If fewer than half of the conversions of any channel worked, the frame is sent
  // with zero intensities, which the PC side turns into a gap (NaN) instead of a wrong value.
  int64_t acc[3][2] = {{0, 0}, {0, 0}, {0, 0}};
  uint8_t cnt[3][2] = {{0, 0}, {0, 0}, {0, 0}};
  int32_t highest = 0;
  const uint8_t muxes[2] = {MUX_D1, MUX_D2};
  for (uint8_t k = 0; k < n_avg; ++k) {
    for (int src = 0; src < 3; ++src) {   // 0 dark, 1 = 760, 2 = 850
      digitalWrite(led760_, src == 1);
      digitalWrite(led850_, src == 2);
      delayMicroseconds(LED_SETTLE_US);
      for (int d = 0; d < 2; ++d) {
        int32_t v = read_channel_(muxes[d]);
        if (v != INT32_MIN) {
          acc[src][d] += v;
          if (v > highest) highest = v;
          ++cnt[src][d];
        }
      }
    }
    digitalWrite(led760_, LOW);
    digitalWrite(led850_, LOW);
  }
  NirsFrame f;
  f.t_ms = millis();
  bool ok = true;
  for (int src = 0; src < 3; ++src)
    for (int d = 0; d < 2; ++d) ok &= 2 * cnt[src][d] >= n_avg && cnt[src][d] > 0;
  if (!ok) {
    f.flags = NirsFrame::TIMEOUT;
    return f;
  }
  if (highest >= kMaxLinearCounts) f.flags |= NirsFrame::SATURATED;
  for (int d = 0; d < 2; ++d) {
    f.dark[d] = (int32_t)(acc[0][d] / cnt[0][d]);
    f.i760[d] = (int32_t)(acc[1][d] / cnt[1][d]) - f.dark[d];
    f.i850[d] = (int32_t)(acc[2][d] / cnt[2][d]) - f.dark[d];
    if (f.dark[d] > kMaxLinearCounts / 2) f.flags |= NirsFrame::AMBIENT;
  }
  return f;
}
