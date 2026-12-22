// Text lines between the rig and the PC. Every line carries a running number and a checksum:
//
//   P,12345,87.41,3,2048,87.1|01A7*9C1E
//   ^ payload                 ^ number, 4 hex digits, one more with every line
//                                  ^ CRC-16/CCITT-FALSE of everything before the '*'
//
// The PC drops a damaged line and sees from the numbers how many lines are missing.
#pragma once
#include <stddef.h>
#include <stdint.h>

uint16_t crc16(const char* data, size_t len);

class LineWriter {
 public:
  static constexpr size_t kMaxLine = 240;
  // returns false if the line could not be taken; its number is used up anyway, so the PC notices the gap
  typedef bool (*Sink)(const char* line, size_t len, void* context);

  LineWriter(Sink sink, void* context) : sink_(sink), context_(context) {}
  void print(const char* format, ...) __attribute__((format(printf, 2, 3)));
  uint32_t dropped() const { return dropped_; }

 private:
  Sink sink_;
  void* context_;
  uint16_t number_ = 0;
  uint32_t dropped_ = 0;
};

enum class Command : uint8_t { NONE, START, STOP, RESET, INFO, UNKNOWN };

// Collects received bytes into commands. A command is a word and a line end, so that a single wrong byte on the cable
// cannot close the cuff. The one exception goes the safe way: an 'x' stops at once, with or without a line end.
class CommandReader {
 public:
  Command feed(char c);

 private:
  static constexpr uint8_t kMax = 16;
  char word_[kMax + 1] = {0};
  uint8_t n_ = 0;
  bool too_long_ = false;
};
