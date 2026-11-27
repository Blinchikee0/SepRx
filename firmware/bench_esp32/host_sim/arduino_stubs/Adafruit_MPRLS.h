#pragma once
#include <stdint.h>
class Adafruit_MPRLS {
 public:
  Adafruit_MPRLS(int8_t reset_pin, int8_t eoc_pin);
  bool begin();
  float readPressure();
};
