"""Drive the rover from the Mac with an Xbox controller.

    pip install -r mac/requirements.txt
    python mac/drive.py                # over Bluetooth (Pico 2 W named "Rover")
    python mac/drive.py --usb          # over the USB cable
    python mac/drive.py --max 50       # raise the speed cap (default is DEFAULT_MAX)

Controls:
    left stick up/down    forward / backward
    left stick left/right turn
    hold RB               turbo (full speed)
    B                     stop (hold)

Sends "D <left> <right>" to the Pico 25 times a second. If this script stops
or the link drops, the Pico's watchdog halts the motors within 0.3 s.
"""

import argparse
import asyncio
import glob
import sys
import time

import pygame
from pygame._sdl2 import controller

NORMAL_SPEED = 50   # % at full stick
TURBO_SPEED = 100
DEFAULT_MAX = 20    # % cap while testing; raise with --max
DEADZONE = 0.12
SEND_HZ = 25

BLE_NAME = "Rover"
UART_RX = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"  # we write commands here
UART_TX = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"  # the Pico notifies replies here


class UsbLink:
    def __init__(self, port):
        import serial
        self.port = port or self.find_port()
        self.serial = serial.Serial(self.port, 115200, timeout=0.5)

    @staticmethod
    def find_port():
        ports = glob.glob("/dev/cu.usbmodem*")
        if not ports:
            sys.exit("Pico not found. Is the USB cable plugged in?")
        return ports[0]

    async def connect(self):
        self.serial.write(b"P\n")
        await asyncio.sleep(0.3)
        reply = self.serial.read(self.serial.in_waiting).decode(errors="ignore").strip()
        print("Pico on", self.port, "-", reply or "(no reply yet)")

    def connected(self):
        return True

    async def send(self, line):
        self.serial.write(line.encode() + b"\n")

    async def close(self):
        self.serial.write(b"S\n")
        self.serial.close()


class BleLink:
    def __init__(self):
        self.client = None

    async def connect(self):
        from bleak import BleakClient, BleakScanner
        while True:
            print(f"Looking for '{BLE_NAME}' over Bluetooth...")
            device = await BleakScanner.find_device_by_name(BLE_NAME, timeout=10)
            if device is None:
                print("Not found. Is the rover powered on (LED blinking)?")
                continue
            self.client = BleakClient(device)
            try:
                await self.client.connect()
                break
            except Exception as e:
                print("Connect failed:", e)
        replies = []
        await self.client.start_notify(UART_TX, lambda _, data: replies.append(bytes(data)))
        await self.send("P")
        await asyncio.sleep(0.5)
        reply = b"".join(replies).decode(errors="ignore").strip()
        print("Rover connected over Bluetooth -", reply or "(no reply yet)")

    def connected(self):
        return self.client is not None and self.client.is_connected

    async def send(self, line):
        await self.client.write_gatt_char(UART_RX, line.encode() + b"\n", response=False)

    async def close(self):
        if self.connected():
            try:
                await self.send("S")
                await self.client.disconnect()
            except Exception:
                pass


def axis(pad, which):
    v = pad.get_axis(which) / 32767
    if abs(v) < DEADZONE:
        return 0.0
    return max(-1.0, min(1.0, v))


def mix(throttle, turn, max_speed):
    """Arcade drive: stick up/down is speed, left/right is turning."""
    left = throttle + turn
    right = throttle - turn
    biggest = max(1.0, abs(left), abs(right))
    return (round(left / biggest * max_speed),
            round(right / biggest * max_speed))


def wait_for_controller():
    print("Waiting for Xbox controller (pair it with the Mac or plug it in)...")
    while True:
        pygame.event.pump()
        if controller.get_count() > 0:
            pad = controller.Controller(0)
            print("Controller:", pad.name)
            return pad
        time.sleep(0.5)


async def run(args):
    normal_speed = min(NORMAL_SPEED, args.max)
    turbo_speed = min(TURBO_SPEED, args.max)
    print(f"Speed: {normal_speed} %, turbo {turbo_speed} %")

    link = UsbLink(args.port) if args.usb else BleLink()
    await link.connect()

    pygame.init()
    controller.init()
    pad = wait_for_controller()

    last = (None, None)
    try:
        while True:
            pygame.event.pump()
            if not pad.attached():
                await link.send("S")
                pad = wait_for_controller()
            if not link.connected():
                print("\nLink lost (rover stopped by its watchdog). Reconnecting...")
                await link.connect()

            if pad.get_button(pygame.CONTROLLER_BUTTON_B):
                left, right = 0, 0
            else:
                max_speed = turbo_speed if pad.get_button(pygame.CONTROLLER_BUTTON_RIGHTSHOULDER) else normal_speed
                throttle = -axis(pad, pygame.CONTROLLER_AXIS_LEFTY)  # stick up = negative
                turn = axis(pad, pygame.CONTROLLER_AXIS_LEFTX)
                left, right = mix(throttle, turn, max_speed)

            try:
                await link.send(f"D {left} {right}")
            except Exception as e:
                print("\nSend failed:", e)
            if (left, right) != last:
                print(f"\rleft {left:4d}  right {right:4d}", end="", flush=True)
                last = (left, right)
            await asyncio.sleep(1 / SEND_HZ)
    finally:
        await link.close()
        print("\nStopped.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--usb", action="store_true", help="use the USB cable instead of Bluetooth")
    parser.add_argument("--port", default=None, help="serial port of the Pico (with --usb)")
    parser.add_argument("--max", type=int, default=DEFAULT_MAX,
                        help="speed cap in %% for everything, turbo included (e.g. --max 10 for testing)")
    args = parser.parse_args()
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
