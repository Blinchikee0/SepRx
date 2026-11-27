// Minimal stand-ins for the Arduino-ESP32 API, only for a compile check of main.cpp and the
// NIRS driver on a PC (host_sim/check_arduino_glue.sh). Nothing here runs.
#pragma once
#include <math.h>
#include <stdint.h>
#include <stdio.h>

#define HIGH 1
#define LOW 0
#define INPUT 0x01
#define OUTPUT 0x03
#define INPUT_PULLUP 0x05
#define INPUT_PULLDOWN 0x09
#define MSBFIRST 1
#define pdTRUE 1

void pinMode(uint8_t pin, uint8_t mode);
void digitalWrite(uint8_t pin, uint8_t val);
int digitalRead(uint8_t pin);
uint16_t analogRead(uint8_t pin);
unsigned long millis();
unsigned long micros();
void delay(uint32_t ms);
void delayMicroseconds(uint32_t us);

class HardwareSerial {
 public:
  void begin(unsigned long baud);
  int available();
  int read();
  int printf(const char* fmt, ...) __attribute__((format(printf, 2, 3)));
};
extern HardwareSerial Serial;

typedef void* QueueHandle_t;
typedef void (*TaskFunction_t)(void*);
QueueHandle_t xQueueCreate(uint32_t len, uint32_t item_size);
int xQueueSend(QueueHandle_t q, const void* item, uint32_t ticks);
int xQueueReceive(QueueHandle_t q, void* item, uint32_t ticks);
int xTaskCreatePinnedToCore(TaskFunction_t fn, const char* name, uint32_t stack, void* arg, unsigned prio,
                            void* handle, int core);
