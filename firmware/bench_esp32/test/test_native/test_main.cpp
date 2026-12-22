// PlatformIO native tests:  pio test -e native
#include <unity.h>

#include "../../host_sim/scenarios.h"

void setUp() {}
void tearDown() {}

void test_normal() { TEST_ASSERT_TRUE(scenario_normal()); }
void test_stop() { TEST_ASSERT_TRUE(scenario_stop_during_hold()); }
void test_leak() { TEST_ASSERT_TRUE(scenario_leak_timeout()); }
void test_not_armed() { TEST_ASSERT_TRUE(scenario_not_armed()); }
void test_rest() { TEST_ASSERT_TRUE(scenario_rest_interval()); }
void test_rest_after_abort() { TEST_ASSERT_TRUE(scenario_rest_after_abort()); }
void test_daily_cap() { TEST_ASSERT_TRUE(scenario_daily_cap()); }
void test_cap() { TEST_ASSERT_TRUE(scenario_hypertensive_above_cap()); }
void test_short_window() { TEST_ASSERT_TRUE(scenario_hw_window_short()); }
void test_bp_sweep() { TEST_ASSERT_TRUE(scenario_bp_sweep()); }

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_normal);
  RUN_TEST(test_stop);
  RUN_TEST(test_leak);
  RUN_TEST(test_not_armed);
  RUN_TEST(test_rest);
  RUN_TEST(test_rest_after_abort);
  RUN_TEST(test_daily_cap);
  RUN_TEST(test_cap);
  RUN_TEST(test_short_window);
  RUN_TEST(test_bp_sweep);
  return UNITY_END();
}
