#pragma once
#include <stdint.h>
#define SPI_MODE1 1
struct SPISettings {
  SPISettings(uint32_t c, uint8_t o, uint8_t m) : clock(c), order(o), mode(m) {}
  uint32_t clock;
  uint8_t order, mode;
};
class SPIClass {
 public:
  void begin(int8_t sck, int8_t miso, int8_t mosi, int8_t ss);
  void beginTransaction(SPISettings s);
  uint8_t transfer(uint8_t data);
  void endTransaction();
};
extern SPIClass SPI;
