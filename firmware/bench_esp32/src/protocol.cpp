#include "protocol.h"

#include <stdarg.h>
#include <stdio.h>
#include <string.h>

uint16_t crc16(const char* data, size_t len) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < len; ++i) {
    crc ^= (uint16_t)((uint8_t)data[i] << 8);
    for (int bit = 0; bit < 8; ++bit) crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
  }
  return crc;
}

void LineWriter::print(const char* format, ...) {
  constexpr size_t kTail = 12;   // "|01A7*9C1E\n" and the final zero
  char line[kMaxLine + kTail];
  va_list args;
  va_start(args, format);
  int n = vsnprintf(line, kMaxLine, format, args);
  va_end(args);
  const unsigned number = number_++;
  if (n < 0) {
    ++dropped_;
    return;
  }
  size_t len = (size_t)n < kMaxLine ? (size_t)n : kMaxLine - 1;
  len += (size_t)snprintf(line + len, kTail, "|%04X", number);
  len += (size_t)snprintf(line + len, kTail - 5, "*%04X\n", (unsigned)crc16(line, len));
  if (!sink_(line, len, context_)) ++dropped_;
}

Command CommandReader::feed(char c) {
  if (c == 'x' || c == 'X') {
    n_ = 0;
    too_long_ = false;
    return Command::STOP;
  }
  if (c != '\n' && c != '\r') {
    if (n_ < kMax) word_[n_++] = c;
    else too_long_ = true;
    return Command::NONE;
  }
  word_[n_] = 0;
  const bool empty = n_ == 0, bad = too_long_;
  n_ = 0;
  too_long_ = false;
  if (empty) return Command::NONE;
  if (bad) return Command::UNKNOWN;
  if (!strcmp(word_, "s") || !strcmp(word_, "start")) return Command::START;
  if (!strcmp(word_, "r") || !strcmp(word_, "reset")) return Command::RESET;
  if (!strcmp(word_, "i") || !strcmp(word_, "info")) return Command::INFO;
  if (!strcmp(word_, "stop")) return Command::STOP;
  return Command::UNKNOWN;
}
