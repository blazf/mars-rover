#!/bin/sh
# Flash rover.uf2 over the USB cable, no BOOTSEL button needed:
# opening the Pico's serial port at 1200 baud reboots it into its bootloader.
set -e
cd "$(dirname "$0")"
if [ ! -d /Volumes/RP2350 ]; then
    port=$(ls /dev/cu.usbmodem* 2>/dev/null | head -1)
    [ -n "$port" ] || { echo "Pico not found. Is the USB cable plugged in?"; exit 1; }
    stty -f "$port" 1200 || true
    i=0
    while [ ! -d /Volumes/RP2350 ] && [ $i -lt 40 ]; do sleep 0.25; i=$((i + 1)); done
    [ -d /Volumes/RP2350 ] || { echo "No RP2350 drive. Hold BOOTSEL while plugging in, then run this again."; exit 1; }
    sleep 2   # macOS shows the drive before it can be written to
fi
# The Pico restarts as soon as the copy ends, so cp may complain about the drive vanishing.
cp -X rover.uf2 /Volumes/RP2350/ 2>/dev/null || true
i=0
while [ -d /Volumes/RP2350 ] && [ $i -lt 20 ]; do sleep 0.25; i=$((i + 1)); done
if [ -d /Volumes/RP2350 ]; then
    echo "Copy didn't take: the RP2350 drive is still there. Run this again."
    exit 1
fi
echo "Flashed rover.uf2"
