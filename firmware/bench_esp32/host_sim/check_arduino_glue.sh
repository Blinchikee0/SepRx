#!/bin/sh
# Compile check (no link, no run) of the Arduino-dependent firmware against stub headers, for both
# watchdog APIs. Catches syntax, type and format-string errors in our code, not library mismatches.
set -e
cd "$(dirname "$0")"
CXX="${CXX:-g++}"
for idf in 5 4; do
  $CXX -std=gnu++17 -fsyntax-only -Wall -Wextra -Wformat=2 -Werror -DESP_IDF_VERSION_MAJOR=$idf \
    -Iarduino_stubs -I../src ../src/main.cpp ../src/nirs_ads1256.cpp
done
echo "Arduino glue compiles against stubs (ESP-IDF 4 and 5 watchdog APIs)"
