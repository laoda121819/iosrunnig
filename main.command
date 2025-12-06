#!/usr/bin/env sh
cd "$(dirname "${BASH_SOURCE[0]}")"
if [ -f "./code/main.py" ]; then
    python3 code/main.py
elif [ -f "./main.py" ]; then
    python3 main.py
else
    chmod +x ./main.bin
    ./main.bin
fi
