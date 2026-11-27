#pragma once
#include <stdint.h>
struct sensors_vec_t { float x, y, z; };
struct sensors_event_t { sensors_vec_t acceleration; };
class Adafruit_LIS3DH {
 public:
  bool begin(uint8_t addr);
  bool getEvent(sensors_event_t* e);
};
