// The three sensors on the I2C bus. Nothing here waits: a pressure conversion is started in one step of the control
// loop and collected in the next, so a sensor that stops answering costs a few hundred microseconds and not the loop.
#pragma once
#include <Arduino.h>
#include <Wire.h>

// Honeywell MPRLS0025PA, 0 to 25 psi absolute
class Mprls {
 public:
  static constexpr uint8_t kAddress = 0x18;
  explicit Mprls(TwoWire& bus) : bus_(bus) {}
  void request();
  // hPa, NAN if the conversion is not ready or the sensor reports an error
  float collect();

 private:
  TwoWire& bus_;
};

class Lis3dh {
 public:
  static constexpr uint8_t kAddress = 0x19;   // SDO to 3.3 V, because 0x18 belongs to the MPRLS
  explicit Lis3dh(TwoWire& bus) : bus_(bus) {}
  bool begin();
  float magnitude();        // m/s^2, NAN if the sensor does not answer

 private:
  bool write_(uint8_t reg, uint8_t value);
  bool read_(uint8_t reg, uint8_t* data, uint8_t n);
  TwoWire& bus_;
  bool ready_ = false;
  uint32_t t_retry_ = 0;
};

// TMP117 at the address chosen by its ADDR pin; false if it is not connected
bool read_tmp117(TwoWire& bus, uint8_t address, float& celsius);
