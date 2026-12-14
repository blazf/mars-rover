#!/bin/sh
# Build rover.uf2. Needs the tools in ~/pico (see README.md in this folder).
set -e
cd "$(dirname "$0")"
export PICO_SDK_PATH="$HOME/pico/pico-sdk"
export PICO_TOOLCHAIN_PATH="$HOME/pico/arm-gnu-toolchain-14.2.rel1-darwin-arm64-arm-none-eabi"
cmake -S . -B build -G Ninja -DPICO_BOARD=pico2_w -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build build
cp build/rover.uf2 rover.uf2
echo "Built $(pwd)/rover.uf2"
