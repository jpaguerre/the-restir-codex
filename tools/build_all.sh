#!/bin/bash
# Builds the given methods, or all of them, one after the other. usage: tools/build_all.sh [names]
cd "$(dirname "$0")/.."; mkdir -p logs
[ $# -gt 0 ] || set -- $(ls methods)
for r in "$@"; do cmd //c "tools\\build.bat $r" > logs/build_$r.log 2>&1; echo "$r exit=$?"; done
