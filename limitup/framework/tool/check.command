#!/bin/sh
# Mac/Linux: double-click after 15:00 Vietnam time. Reads holdings.csv next to this file. Places no orders.
cd "$(dirname "$0")/../../.." && python3 src/limitup_daily.py
printf '\nPress Enter to close.'; read _
