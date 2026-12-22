// One reading of the light sensor: dark, 760 nm and 850 nm at both detectors, dark already subtracted.
#pragma once
#include <stdint.h>

struct NirsFrame {
  enum Flags : uint8_t {
    TIMEOUT = 1,    // too many conversions missing, the light values are zero
    SATURATED = 2,  // a detector is above the range of the converter
    AMBIENT = 4     // more than half of the range is used up by room light
  };
  uint32_t t_ms = 0;
  int32_t dark[2] = {0, 0};
  int32_t i760[2] = {0, 0};
  int32_t i850[2] = {0, 0};
  uint8_t flags = 0;
};

// The ADS1256 is linear up to 3.0 V while its input buffer is on (2 V below its 5 V supply). Full scale is 2 x 2.5 V.
constexpr int32_t kMaxLinearCounts = (int32_t)(3.0 / 5.0 * 8388607);
