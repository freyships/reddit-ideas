#!/bin/sh
# Maintainers: the skills are installed one folder at a time, so each carries its own copy of the shared scripts.
# Edit them in skill/can-i-win/scripts/ (wincheck.py) and skill/niche-miner/scripts/ (common.py, setup.py), then run this.
cd "$(dirname "$0")/../skill" || exit 1
for s in */; do
  [ "$s" = "can-i-win/" ] || cp can-i-win/scripts/wincheck.py "$s/scripts/"
  [ "$s" = "niche-miner/" ] || cp niche-miner/scripts/common.py niche-miner/scripts/setup.py "$s/scripts/"
done
md5sum */scripts/wincheck.py */scripts/common.py */scripts/setup.py 2>/dev/null || md5 */scripts/wincheck.py */scripts/common.py */scripts/setup.py
