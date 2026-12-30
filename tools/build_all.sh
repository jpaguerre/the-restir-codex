#!/bin/bash
# Builds the given programs, or all of them, one after the other. usage: tools/build_all.sh [names]
cd "$(dirname "$0")/.."
mkdir -p logs

if [ $# -eq 0 ]; then
  set -- $(ls methods)
fi
for name in "$@"; do
  cmd //c "tools\\build.bat $name" > "logs/build_$name.log" 2>&1
  echo "$name exit=$?"
done
