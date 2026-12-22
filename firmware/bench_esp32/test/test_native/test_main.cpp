// pio test -e native
#include <unity.h>

#include "../../host_sim/scenarios.h"

static const Scenario* current;

void setUp() {}
void tearDown() {}
static void run_current() { TEST_ASSERT_TRUE_MESSAGE(current->run(false), current->name); }

int main() {
  UNITY_BEGIN();
  for (const Scenario& s : kScenarios) {
    current = &s;
    UnityDefaultTestRun(run_current, s.name, __LINE__);
  }
  return UNITY_END();
}
