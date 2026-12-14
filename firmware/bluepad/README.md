# Xbox controller straight to the Pico (Bluepad32)

This firmware lets the Xbox controller connect to the Pico 2 W directly over Bluetooth, with no Mac. It's C, built on [Bluepad32](https://github.com/ricardoquesada/bluepad32), and it replaces MicroPython on the Pico. To go back, see [Back to MicroPython](#back-to-micropython).

## Controls

| Control | Does |
|---|---|
| Left stick | Drive: up/down is speed, left/right turns |
| Hold **RB** | Turbo: double speed, at most 100 % |
| Hold **B** | Stop |
| D-pad up / down | Speed level 20 → 35 → 50 → 75 → 100 %. The controller buzzes at each step. Every power-up starts at 20 %. |

The Pico's LED blinks while it waits for the controller and stays on once it's connected. The controller buzzes when it connects.

**Safety:** the motors start stopped. If the controller switches off or goes out of range, the rover stops within about 0.7 s.

## Pairing (once)

1. **Unpair the controller from the Mac first** (System Settings → Bluetooth → Xbox Wireless Controller → Forget), or it will connect to the Mac instead.
2. Power on the rover. The LED blinks.
3. Turn on the controller (Xbox button), then hold its small **pair button** (top edge, next to the USB port) for 3 seconds until the Xbox logo flashes fast.
4. The controller buzzes and the LED stays on: done. From now on, switching the controller on is enough.

The controller needs firmware 5.15 or newer (it uses Bluetooth LE). Update it with the Xbox Accessories app if it won't pair.

## USB cable

The USB text commands still work when no controller is connected, so `.venv/bin/python mac/drive.py --usb` stays a backup:

| Command | Does |
|---|---|
| `D <left> <right>` | Drive, each side −100..100. Stops if no command comes for 0.3 s. |
| `S` | Stop |
| `P` | Answers `PONG` |
| `F` | Forget paired controllers |

Driving the Mac over Bluetooth (`mac/drive.py` without `--usb`) doesn't work with this firmware.

## Flashing

`rover.uf2` in this folder is ready to use. With this firmware already on the Pico, plug in the USB cable and run:

```bash
firmware/bluepad/flash.sh
```

It reboots the Pico into its bootloader over the cable and copies `rover.uf2`. The first time (or if that fails):

1. Hold the Pico's **BOOTSEL** button while plugging in the USB cable (or, while MicroPython is still on it: `.venv/bin/mpremote bootloader`). A drive called **RP2350** appears.
2. Copy `rover.uf2` onto it. The Pico restarts with the new firmware.

## Building

The tools live outside the repo, in `~/pico`:

| What | Where |
|---|---|
| ARM GNU Toolchain 14.2 | `~/pico/arm-gnu-toolchain-14.2.rel1-darwin-arm64-arm-none-eabi` (from developer.arm.com) |
| Pico SDK 2.3.1, with submodules | `~/pico/pico-sdk` |
| Bluepad32 5.0.0-beta1 | `~/pico/bluepad32` |
| cmake, ninja | Homebrew |

```bash
firmware/bluepad/build.sh
```

| File | What |
|---|---|
| [`src/rover.c`](src/rover.c) | The drive logic: controller, USB commands, motors, safety stops |
| [`src/main.c`](src/main.c) | Start-up |
| [`src/sdkconfig.h`](src/sdkconfig.h), [`src/btstack_config.h`](src/btstack_config.h) | Bluepad32 and Bluetooth settings (from Bluepad32's Pico W example) |

## Back to MicroPython

1. Download the Pico 2 W MicroPython `.uf2` from [micropython.org/download/RPI_PICO2_W](https://micropython.org/download/RPI_PICO2_W/).
2. Hold BOOTSEL, plug in, copy it onto the RP2350 drive.
3. Copy the old firmware back: `.venv/bin/mpremote cp firmware/main.py :main.py`
