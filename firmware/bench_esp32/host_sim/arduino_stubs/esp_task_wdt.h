#pragma once
#include <stdint.h>
#ifndef ESP_IDF_VERSION_MAJOR
#define ESP_IDF_VERSION_MAJOR 5
#endif
typedef struct {
  uint32_t timeout_ms;
  uint32_t idle_core_mask;
  bool trigger_panic;
} esp_task_wdt_config_t;
int esp_task_wdt_reconfigure(const esp_task_wdt_config_t* cfg);
int esp_task_wdt_init(uint32_t timeout_s, bool panic);
int esp_task_wdt_add(void* task);
int esp_task_wdt_reset();
