// SepRx bench rig on an ESP32-S3-DevKitC-1. This file only connects the hardware to app.cpp, which makes the decisions.
// The lines on the serial port are described in README.md.
//
// NOT A MEDICAL DEVICE. Read docs/07_build_guide.md (safety) before connecting a cuff to a person.
//
//   control task  core 1, priority 10, every 10 ms: read sensors, App::step, set pins
//   light task    core 0, priority 1: one frame of the converter after the other
//   serial task   core 1, priority 2: sends the lines, so a PC that stops reading cannot stop the control task
#include <Arduino.h>
#include <Preferences.h>
#include <SPI.h>
#include <Wire.h>
#include <esp_system.h>
#include <esp_task_wdt.h>
#include <freertos/stream_buffer.h>

#include "app.h"
#include "config.h"
#include "i2c_sensors.h"
#include "nirs_ads1256.h"

static bool queue_line(const char* line, size_t len, void*);

static App app(queue_line, nullptr);
static Mprls cuff_sensor(Wire);
static Lis3dh motion_sensor(Wire);
static NirsFrontEnd nirs;
static Preferences flash;
static QueueHandle_t frames;
static StreamBufferHandle_t tx, rx;

static bool queue_line(const char* line, size_t len, void*) {
  if (!tx || xStreamBufferSpacesAvailable(tx) < len) return false;   // a whole line or nothing
  return xStreamBufferSend(tx, line, len, 0) == len;
}

static void serial_task(void*) {
  uint8_t buffer[256];
  for (;;) {
    while (Serial.available()) {
      const char c = (char)Serial.read();
      xStreamBufferSend(rx, &c, 1, 0);
    }
    const size_t n = xStreamBufferReceive(tx, buffer, sizeof buffer, pdMS_TO_TICKS(5));
    if (n) Serial.write(buffer, n);
  }
}

static void light_task(void*) {
  while (!nirs.begin(SPI, pins::ADC_CS, pins::ADC_DRDY, pins::LED_760, pins::LED_850)) vTaskDelay(pdMS_TO_TICKS(500));
  for (;;) {
    const NirsFrame f = nirs.read_frame(16);
    xQueueSend(frames, &f, 0);
    vTaskDelay(1);   // read_frame polls without a pause, and the idle task of this core has to run as well
  }
}

static const char* reset_reason() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "power on";
    case ESP_RST_SW: return "software";
    case ESP_RST_PANIC: return "crash";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT: return "watchdog";
    case ESP_RST_BROWNOUT: return "supply voltage";
    default: return "other";
  }
}

static void set_pins(const PinOutputs& o) {
  digitalWrite(pins::PUMP_EN, o.pump);
  digitalWrite(pins::VALVE_EN, o.valve_closed);   // without current the valve is open and the cuff empties
  digitalWrite(pins::LED_ARMED, o.led_window);
  digitalWrite(pins::LED_OCCL, o.led_occlusion);
  digitalWrite(pins::BUZZER, o.buzzer);
  if (o.arm_pulse) {                              // the 555 starts on the edge, a long pulse changes nothing
    digitalWrite(pins::SAFE_ARM, HIGH);
    delayMicroseconds(200);
    digitalWrite(pins::SAFE_ARM, LOW);
  }
}

static SensorReadings read_sensors() {
  SensorReadings in;
  in.t_ms = millis();
  in.cuff_hPa = cuff_sensor.collect();
  cuff_sensor.request();
  in.safety_mV = analogReadMilliVolts(pins::P_SAFETY_ADC) * 1.5f;   // divider 100k/200k
  in.acceleration = motion_sensor.magnitude();
  in.ecg = analogRead(pins::ECG_ADC);
  in.stop_closed = digitalRead(pins::STOP_SENSE) == HIGH;
  in.comparator_ok = digitalRead(pins::OVERP_SENSE) == HIGH;
  in.window_open = digitalRead(pins::SAFE_OK_SENSE) == HIGH;
  return in;
}

static void control_task(void*) {
  uint16_t saved = flash.getUShort("cycles", 0);
  app.boot(millis(), saved, reset_reason());
  esp_task_wdt_add(nullptr);
  uint32_t t_temperature = 0;
  TickType_t wake = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&wake, pdMS_TO_TICKS(10));
    esp_task_wdt_reset();
    char c;
    while (xStreamBufferReceive(rx, &c, 1, 0) == 1) app.received(c);
    NirsFrame f;
    while (xQueueReceive(frames, &f, 0) == pdTRUE) app.frame(f);

    set_pins(app.step(read_sensors()));

    if (app.cycles_to_save() != saved) {
      saved = app.cycles_to_save();
      flash.putUShort("cycles", saved);
    }
    float skin, outer;
    if (millis() - t_temperature >= 1000) {
      t_temperature = millis();
      if (read_tmp117(Wire, 0x48, skin) && read_tmp117(Wire, 0x49, outer)) app.temperature(t_temperature, skin, outer);
    }
  }
}

void setup() {
  // outputs first; until this line the pull-downs on the board keep pump and valve off
  for (int pin : {pins::PUMP_EN, pins::VALVE_EN, pins::SAFE_ARM, pins::BUZZER, pins::LED_ARMED, pins::LED_OCCL}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  pinMode(pins::SAFE_OK_SENSE, INPUT);
  pinMode(pins::STOP_SENSE, INPUT_PULLDOWN);   // a broken wire reads like a pressed button
  pinMode(pins::OVERP_SENSE, INPUT_PULLUP);    // LM393 with open collector: LOW means too much pressure

  Serial.begin(921600);
  Wire.begin(pins::I2C_SDA, pins::I2C_SCL, 400000);
  Wire.setTimeOut(5);
  SPI.begin(pins::SPI_SCLK, pins::SPI_MISO, pins::SPI_MOSI, pins::ADC_CS);
  flash.begin("seprx", false);

  frames = xQueueCreate(8, sizeof(NirsFrame));
  tx = xStreamBufferCreate(16384, 1);
  rx = xStreamBufferCreate(64, 1);

#if ESP_IDF_VERSION_MAJOR >= 5
  esp_task_wdt_config_t wdt = {.timeout_ms = 1000, .idle_core_mask = 0, .trigger_panic = true};
  esp_task_wdt_reconfigure(&wdt);
#else
  esp_task_wdt_init(1, true);
#endif
  xTaskCreatePinnedToCore(light_task, "light", 4096, nullptr, 1, nullptr, 0);
  xTaskCreatePinnedToCore(serial_task, "serial", 4096, nullptr, 2, nullptr, 1);
  xTaskCreatePinnedToCore(control_task, "control", 8192, nullptr, 10, nullptr, 1);
}

void loop() { vTaskDelete(nullptr); }   // everything runs in the three tasks
