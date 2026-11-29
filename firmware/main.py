# Mars rover - drive firmware (runs automatically when the Pico powers up)
#
# Motors start stopped. Commands are text lines, from the USB cable or from
# Bluetooth LE (Pico 2 W, Nordic UART Service, device name "Rover"):
#
#   D <left> <right>   drive, each side -100..100 (negative = backward)
#   S                  stop now
#   P                  ping, answers PONG
#
# Watchdog: if no D command arrives for 300 ms, the motors stop. So if the
# Mac script crashes, the cable comes out or Bluetooth drops, the rover halts.
#
# LED: blinking = waiting for Bluetooth, solid = Bluetooth connected
# (on a Pico without wireless it is just on).
#
# MDD20A truth table: PWM low = brake, PWM high + DIR low = forward,
# PWM high + DIR high = backward.

import sys
import uselect
import utime
from machine import Pin, PWM

try:
    import bluetooth
except ImportError:  # plain Pico: USB only
    bluetooth = None

WATCHDOG_MS = 300
RAMP_STEP = 10      # max speed change (%) per tick, 0 -> 100 % takes 0.2 s
TICK_MS = 20
NAME = "Rover"

# Pico pin -> MDD20A input (see docs/wiring.md). Pins go low before PWM starts.
dir1 = Pin(3, Pin.OUT, value=0)  # left direction
dir2 = Pin(7, Pin.OUT, value=0)  # right direction
pwm1 = PWM(Pin(2, Pin.OUT, value=0))  # left speed
pwm2 = PWM(Pin(6, Pin.OUT, value=0))  # right speed
for p in (pwm1, pwm2):
    p.freq(20000)  # MDD20A max PWM frequency, quiet
    p.duty_u16(0)

try:
    led = Pin("LED", Pin.OUT, value=1)  # Pico W / 2 W: LED is on the wireless chip
except (TypeError, ValueError):
    led = Pin(25, Pin.OUT, value=1)     # plain Pico


class BleUart:
    """Nordic UART Service: the Mac writes lines to RX, we notify on TX."""

    UART = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E") if bluetooth else None
    RX = (bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"),
          bluetooth.FLAG_WRITE | bluetooth.FLAG_WRITE_NO_RESPONSE) if bluetooth else None
    TX = (bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"),
          bluetooth.FLAG_NOTIFY) if bluetooth else None

    def __init__(self, name):
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.ble.config(gap_name=name)
        self.ble.irq(self._irq)
        ((self.tx, self.rx),) = self.ble.gatts_register_services(
            ((self.UART, (self.TX, self.RX)),))
        self.ble.gatts_set_buffer(self.rx, 128, True)
        self.conn = None
        self.buf = b""
        self.lines = []
        self.dropped = False
        name = name.encode()
        uuid = bytes(self.UART)
        self.adv = (b"\x02\x01\x06" + bytes((len(name) + 1, 0x09)) + name
                    + bytes((len(uuid) + 1, 0x07)) + uuid)
        self.advertise()

    def advertise(self):
        self.ble.gap_advertise(100_000, adv_data=self.adv)

    def _irq(self, event, data):
        if event == 1:    # central connected
            self.conn = data[0]
        elif event == 2:  # central disconnected
            self.conn = None
            self.buf = b""
            self.dropped = True
            self.advertise()
        elif event == 3:  # RX written
            self.buf += self.ble.gatts_read(self.rx)
            while b"\n" in self.buf:
                line, self.buf = self.buf.split(b"\n", 1)
                self.lines.append(line.decode())

    def send(self, text):
        if self.conn is not None:
            try:
                self.ble.gatts_notify(self.conn, self.tx, text + "\n")
            except OSError:
                pass


def apply(pwm, dir_pin, speed):
    dir_pin.value(1 if speed < 0 else 0)
    pwm.duty_u16(abs(speed) * 65535 // 100)


def clamp(v):
    return max(-100, min(100, v))


def ramp(current, target):
    if target > current:
        return min(target, current + RAMP_STEP)
    return max(target, current - RAMP_STEP)


ble = BleUart(NAME) if bluetooth else None

target = [0, 0]
current = [0, 0]
last_cmd = utime.ticks_ms()
last_tick = last_cmd

poll = uselect.poll()
poll.register(sys.stdin, uselect.POLLIN)


def handle(line, reply):
    global target, current, last_cmd
    parts = line.split()
    if parts and parts[0] == "D" and len(parts) == 3:
        try:
            target = [clamp(int(parts[1])), clamp(int(parts[2]))]
            last_cmd = utime.ticks_ms()
        except ValueError:
            pass
    elif parts and parts[0] == "S":
        target = [0, 0]
        current = [0, 0]
    elif parts and parts[0] == "P":
        reply("PONG")


print("Rover ready")

try:
    while True:
        if poll.poll(TICK_MS):
            handle(sys.stdin.readline(), print)

        if ble:
            while ble.lines:
                handle(ble.lines.pop(0), ble.send)
            if ble.dropped:  # Bluetooth lost: stop at once
                ble.dropped = False
                target = [0, 0]
                current = [0, 0]

        now = utime.ticks_ms()
        if utime.ticks_diff(now, last_cmd) > WATCHDOG_MS:
            target = [0, 0]
            current = [0, 0]  # stop at once, no ramp
        if utime.ticks_diff(now, last_tick) >= TICK_MS:
            last_tick = now
            current = [ramp(current[0], target[0]), ramp(current[1], target[1])]
        apply(pwm1, dir1, current[0])
        apply(pwm2, dir2, current[1])

        if ble:  # blink while waiting for Bluetooth, solid when connected
            led.value(1 if ble.conn is not None else (now // 500) % 2)
finally:
    apply(pwm1, dir1, 0)
    apply(pwm2, dir2, 0)
