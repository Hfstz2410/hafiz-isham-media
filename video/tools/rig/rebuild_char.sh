#!/bin/sh
# Rebuild one cast member end to end: ./rebuild_char.sh hana
set -e
cd "$(dirname "$0")"
export RIG_CHAR=$1
rm -f ../../assets/chars/$1/parts_raw/head_full.png
mkdir -p ../../assets/chars/$1/faces ../../assets/chars/$1/hands
python3 build_char.py $1 2>/dev/null | tail -1 | cut -c1-60
python3 build_face.py > /dev/null 2>&1
python3 split_face.py > /dev/null
python3 build_hands.py > /dev/null
python3 make_manifest.py
