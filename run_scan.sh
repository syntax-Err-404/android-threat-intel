#!/data/data/com.termux/files/usr/bin/bash

# Navigate to project directory
cd /data/data/com.termux/files/home/android-threat-intel || exit 1

# Run batch threat scan
python threat_lookup.py hashes.txt

