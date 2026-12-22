// SepRx bench firmware - ESP32-S3 (Arduino framework, PlatformIO)
//
// Serial protocol (921600 baud, CSV):
//   P,t_ms,p_mmHg,phase                        100 Hz cuff pressure (oscillometry, control)
//   N,t_ms,d1_760,d2_760,d1_850,d2_850,dark1,dark2,motion,ecg   ~10 Hz NIRS frame
//   E,t_ms,EVENT,info                          phase changes, markers, aborts
// Commands: 's' start cycle, 'r' reset after abort/done, 'x' software abort, 'i' info
//
// NOT A MEDICAL DEVICE.  Read docs/07_build_guide.md (safety) before connecting a cuff to a person.
#include <Adafruit_LIS3DH.h>
#include <Adafruit_MPRLS.h>
#include <Arduino.h>
#include <SPI.h>
#include <Wire.h>
#include <esp_task_wdt.h>

#include "config.h"
#include "nirs_ads1256.h"
#include "vot_fsm.h"

static VotConfig CFG;
static VotFsm fsm(CFG, 100.0f);
static Adafruit_MPRLS mpr(-1, -1);
static Adafruit_LIS3DH lis;
static NirsFrontEnd nirs;
static QueueHandle_t nirs_q;
static float p_atm_hpa = 1013.25f;
static bool motion_since_frame = false;   // latched, so a short movement between two frames is not lost
static Phase last_phase = Phase::IDLE;

static void outputs_safe() {
  digitalWrite(pins::PUMP_EN, LOW);
  digitalWrite(pins::VALVE_EN, LOW);   // NO valve de-energised = OPEN = cuff vents
}

static void nirs_task(void*) {
  for (;;) {
    NirsFrame f = nirs.read_frame(20);
    xQueueSend(nirs_q, &f, 0);
  }
}

static float read_cuff_mmHg(bool& ok) {
  float hpa = mpr.readPressure();
  ok = !isnan(hpa) && hpa > 500 && hpa < 1800;
  return ok ? (hpa - p_atm_hpa) * 0.750062f : 0.0f;
}

static bool read_motion() {
  sensors_event_t e;
  lis.getEvent(&e);
  float a = sqrtf(e.acceleration.x * e.acceleration.x + e.acceleration.y * e.acceleration.y +
                  e.acceleration.z * e.acceleration.z);
  static float a_lp = 9.81f;
  a_lp += 0.02f * (a - a_lp);
  return fabsf(a - a_lp) > 0.6f;   // m/s^2 deviation from the slow average
}

void setup() {
  // 1) outputs to the safe state BEFORE anything else (gate pull-downs on the PCB do this at boot)
  pinMode(pins::PUMP_EN, OUTPUT);
  pinMode(pins::VALVE_EN, OUTPUT);
  outputs_safe();
  pinMode(pins::SAFE_ARM, OUTPUT);
  digitalWrite(pins::SAFE_ARM, LOW);
  pinMode(pins::SAFE_OK_SENSE, INPUT);
  pinMode(pins::STOP_SENSE, INPUT_PULLDOWN);   // NC chain holds it HIGH; pressed/broken -> LOW
  pinMode(pins::OVERP_SENSE, INPUT_PULLUP);    // LM393 open-collector: LOW = overpressure
  pinMode(pins::BUZZER, OUTPUT);
  pinMode(pins::LED_ARMED, OUTPUT);
  pinMode(pins::LED_OCCL, OUTPUT);

  Serial.begin(921600);
  Wire.begin(pins::I2C_SDA, pins::I2C_SCL, 400000);
  SPI.begin(pins::SPI_SCLK, pins::SPI_MISO, pins::SPI_MOSI, pins::ADC_CS);

  bool ok = mpr.begin();
  ok &= lis.begin(0x19);   // SDO tied to 3.3 V, the MPRLS already sits at the fixed address 0x18
  ok &= nirs.begin(SPI, pins::ADC_CS, pins::ADC_DRDY, pins::LED_760, pins::LED_850);
  if (ok) {
    // cuff must be empty and vented at boot; a single bad reading must not poison the zero
    float s = 0;
    int n = 0;
    for (int i = 0; i < 20; ++i) {
      float h = mpr.readPressure();
      if (!isnan(h) && h > 800 && h < 1100) {
        s += h;
        ++n;
      }
    }
    ok = n >= 15;
    if (ok) p_atm_hpa = s / n;
  }
  Serial.printf("E,%lu,BOOT,%s\n", (unsigned long)millis(), ok ? "sensors ok" : "SENSOR INIT FAILED");

  nirs_q = xQueueCreate(8, sizeof(NirsFrame));
  xTaskCreatePinnedToCore(nirs_task, "nirs", 4096, nullptr, 1, nullptr, 0);

  // reset -> GPIOs float -> pull-downs -> valve opens
#if ESP_IDF_VERSION_MAJOR >= 5
  esp_task_wdt_config_t wdt = {.timeout_ms = 1000, .idle_core_mask = 0, .trigger_panic = true};
  esp_task_wdt_reconfigure(&wdt);
#else
  esp_task_wdt_init(1, true);   // Arduino-ESP32 core 2.x (ESP-IDF 4.4)
#endif
  esp_task_wdt_add(nullptr);
}

void loop() {
  static uint32_t next = 0;
  uint32_t now = millis();
  const unsigned long ts = now;   // for %lu in printf
  if ((int32_t)(now - next) < 0) return;
  next = now + 10;                              // 100 Hz control loop
  esp_task_wdt_reset();

  while (Serial.available()) {
    char c = Serial.read();
    if (c == 's') Serial.printf("E,%lu,START,%s\n", ts, fsm.start(now) ? "ok" : "refused (rest/limit/state)");
    if (c == 'r') fsm.reset();
    if (c == 'i')
      Serial.printf("E,%lu,INFO,cycles_today=%u phase=%s\n", ts, (unsigned)fsm.cycles_today(), phase_name(fsm.phase()));
    if (c == 'x') {
      outputs_safe();
      FsmInputs in;
      in.t_ms = now;
      in.stop = true;
      fsm.step(in);
    }
  }

  FsmInputs in;
  in.t_ms = now;
  in.p_mmHg = read_cuff_mmHg(in.sensor_ok);
  in.motion = read_motion();
  motion_since_frame |= in.motion;
  in.stop = digitalRead(pins::STOP_SENSE) == LOW;
  in.overpressure = digitalRead(pins::OVERP_SENSE) == LOW;
  in.safe_ok = digitalRead(pins::SAFE_OK_SENSE) == HIGH;

  FsmOutputs o = fsm.step(in);
  if (o.arm_pulse) {                            // trigger the 555 window (active-low TRIG via NPN)
    digitalWrite(pins::SAFE_ARM, HIGH);
    delayMicroseconds(200);
    digitalWrite(pins::SAFE_ARM, LOW);
  }
  digitalWrite(pins::PUMP_EN, o.pump ? HIGH : LOW);
  digitalWrite(pins::VALVE_EN, o.valve_closed ? HIGH : LOW);
  digitalWrite(pins::LED_ARMED, in.safe_ok);
  digitalWrite(pins::LED_OCCL, o.valve_closed);
  digitalWrite(pins::BUZZER, o.phase == Phase::ABORT && ((now / 250) % 2));

  if (o.phase != last_phase) {
    const CycleMarkers& m = fsm.markers();
    Serial.printf("E,%lu,PHASE,%s,%s,target=%.1f,sbp=%.1f,map=%.1f\n", ts, phase_name(o.phase), o.reason,
                  m.target, m.sbp, m.map);
    last_phase = o.phase;
  }
  Serial.printf("P,%lu,%.2f,%d\n", ts, in.p_mmHg, (int)o.phase);

  NirsFrame f;
  while (xQueueReceive(nirs_q, &f, 0) == pdTRUE) {
    Serial.printf("N,%lu,%ld,%ld,%ld,%ld,%ld,%ld,%d,%d\n", (unsigned long)f.t_ms, (long)f.i760[0], (long)f.i760[1],
                  (long)f.i850[0], (long)f.i850[1], (long)f.dark[0], (long)f.dark[1], (int)motion_since_frame,
                  analogRead(pins::ECG_ADC));
    motion_since_frame = false;
  }
}
