#include "i2c_sensors.h"

#include <math.h>

void Mprls::request() {
  bus_.beginTransmission(kAddress);
  bus_.write((uint8_t)0xAA);
  bus_.write((uint8_t)0x00);
  bus_.write((uint8_t)0x00);
  bus_.endTransmission(true);
}

float Mprls::collect() {
  if (bus_.requestFrom(kAddress, (uint8_t)4) != 4) return NAN;
  const uint8_t status = (uint8_t)bus_.read();
  uint32_t raw = 0;
  for (int i = 0; i < 3; ++i) raw = (raw << 8) | (uint8_t)bus_.read();
  // 0x40 powered, 0x20 busy, 0x04 memory error, 0x01 saturated: only "powered" alone is a good reading
  if (status != 0x40) return NAN;
  constexpr float kLow = 0x19999A, kHigh = 0xE66666;   // 10 % and 90 % of 24 bits
  const float hPa = ((float)raw - kLow) * 25.0f / (kHigh - kLow) * 68.947573f;
  return hPa > 500 && hPa < 1700 ? hPa : NAN;
}

bool Lis3dh::write_(uint8_t reg, uint8_t value) {
  bus_.beginTransmission(kAddress);
  bus_.write(reg);
  bus_.write(value);
  return bus_.endTransmission(true) == 0;
}

bool Lis3dh::read_(uint8_t reg, uint8_t* data, uint8_t n) {
  bus_.beginTransmission(kAddress);
  bus_.write((uint8_t)(reg | 0x80));   // the top bit makes the address count up
  if (bus_.endTransmission(false) != 0 || bus_.requestFrom(kAddress, n) != n) return false;
  for (uint8_t i = 0; i < n; ++i) data[i] = (uint8_t)bus_.read();
  return true;
}

bool Lis3dh::begin() {
  uint8_t id = 0;
  // CTRL_REG1: 100 Hz, three axes. CTRL_REG4: block update, 2 g, high resolution
  ready_ = read_(0x0F, &id, 1) && id == 0x33 && write_(0x20, 0x57) && write_(0x23, 0x88);
  return ready_;
}

float Lis3dh::magnitude() {
  if (!ready_ && millis() - t_retry_ > 1000) {   // the head may have been plugged in later
    t_retry_ = millis();
    begin();
  }
  uint8_t d[6];
  if (!ready_ || !read_(0x28, d, 6)) {
    ready_ = false;
    return NAN;
  }
  float sum = 0;
  for (int i = 0; i < 3; ++i) {
    const float a = (int16_t)(d[2 * i] | (d[2 * i + 1] << 8)) / 16000.0f * 9.80665f;   // 1 mg per step, 12 bits on the left
    sum += a * a;
  }
  return sqrtf(sum);
}

bool read_tmp117(TwoWire& bus, uint8_t address, float& celsius) {
  bus.beginTransmission(address);
  bus.write((uint8_t)0);
  if (bus.endTransmission(false) != 0 || bus.requestFrom(address, (uint8_t)2) != 2) return false;
  const uint8_t hi = (uint8_t)bus.read(), lo = (uint8_t)bus.read();
  celsius = (int16_t)((hi << 8) | lo) / 128.0f;
  return true;
}
