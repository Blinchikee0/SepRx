// Minimal ADS1256 driver + time-multiplexed dual-wavelength NIRS front end.
// Frame = {dark, 760 nm, 850 nm} x {detector 1 (15 mm), detector 2 (30 mm)}; ambient light
// is removed by subtracting the dark sample of the same frame.
#pragma once
#include <Arduino.h>
#include <SPI.h>

struct NirsFrame {
  uint32_t t_ms;
  int32_t dark[2];
  int32_t i760[2];
  int32_t i850[2];
};

class NirsFrontEnd {
 public:
  bool begin(SPIClass& spi, int cs, int drdy, int led760, int led850);
  // averages `n_avg` raw frames (≈ 5 ms each) -> one output frame
  NirsFrame read_frame(uint8_t n_avg = 20);

 private:
  int32_t read_channel_(uint8_t mux);
  void cmd_(uint8_t c);
  void wreg_(uint8_t reg, uint8_t val);
  bool wait_drdy_(uint32_t timeout_us = 5000);
  SPIClass* spi_ = nullptr;
  int cs_ = -1, drdy_ = -1, led760_ = -1, led850_ = -1;
  SPISettings set_{1920000, MSBFIRST, SPI_MODE1};
};
