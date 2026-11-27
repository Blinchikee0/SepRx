#pragma once
#include <stdint.h>
class TwoWire {
 public:
  bool begin(int sda, int scl, uint32_t freq);
};
extern TwoWire Wire;
