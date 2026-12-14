# Bill of materials

Status: ✅ have · 📦 ordered · 🛒 to buy · ⏳ later phase

## Chassis and drive

| Part | Qty | Why | Status |
|---|---|---|---|
| DAGU Wild Thumper 6WD chassis with 6 gearmotors | 1 | The rover body. Motors are rated for about 7.2 V; each draws ~0.4 A free-running and up to **6.6 A when stalled** ([Pololu](https://www.pololu.com/product/1561)). | ✅ |
| [Cytron MDD20A](https://thepihut.com/collections/cytron/products/20a-6v-30v-2-channel-dc-motor-driver) dual motor driver | 1 | Two channels (left side, right side), **20 A per channel**, works with the Pico's 3.3 V signals. Three stalled motors on one side can draw ~20 A, so smaller drivers (L298N etc.) are not enough. | ✅ |

## Power

| Part | Qty | Why | Status |
|---|---|---|---|
| Lectron Pro 2S LiPo, 7.4 V 2000 mAh 25C, XT60 | 1 | Main battery. 25C × 2 Ah = 50 A burst, enough for all motors. | ✅ |
| XT60 male connector (rover side) | 1 | Matches the battery. Only fits one way round, which protects the motor driver from a reversed battery. Unplugging it is the off switch until the power switch arrives. | ✅ |
| Inline ATO/ATC blade fuse holder, 12 AWG, with fuse assortment (5–40 A) | 1 pack of 4 | **20 A fuse (yellow)** on the main line protects the wiring from a short. Small fuses (5–10 A) are for Phase 2/3 circuits. Do **not** use the 30/40 A fuses on this rover. | ✅ |
| [Pololu #2813](https://www.pololu.com/product/2813) Big Pushbutton Power Switch, HP (16 A) | 1 | Main power switch: push on, push off, reverse-battery protection, and the Pico can switch it off on low battery. Backordered — fallback is a BEP 20 A @ 12 V DC rocker. | 📦 |
| 16 AWG silicone wire, red and black | ~1 m each | Battery → fuse → switch → driver → motors. | ✅ |
| LiPo voltage checker / alarm (BX100 type, 1–8S) | 2 | Plugs into the balance lead and beeps when a cell drops below the set voltage (set to **3.5 V**). | ✅ |
| 5 V buck converter, MP1584EN, 5–30 V in, 1.8 A out (MTDELE, pack of 6) | 1 (+5 spares) | Powers the Pico from the battery in Phase 2: IN± to the battery after the fuse, OUT+ → VSYS (pin 39), OUT− → GND (pin 38). No reverse-polarity protection, so check IN+ / IN− twice. Not for servos. | ✅ |

## Electronics

| Part | Qty | Why | Status |
|---|---|---|---|
| Raspberry Pi Pico (RP2040, headers soldered) | 1 | Brains for Phase 1. | ✅ |
| SunFounder Thales kit | 1 | Breadboard, jumper wires, resistors (battery voltage divider), potentiometer (manual motor test), buzzer (horn), WS2812 strip (lights), I2C LCD1602 (status display), 9g servo (Phase 3 prototyping). | ✅ |
| Raspberry Pi Pico 2 W (with headers) | 1 | Drop-in wireless replacement for Phase 2 (Bluetooth LE to the iPhone). | ✅ |
| Pico screw-terminal expansion board (73 × 55 mm, JESSINIE) | 1 | Pico plugs in, every pin gets a screw terminal, so wires can't shake loose on the rover. Goes on a 3D-printed mount. | ✅ |

![Thales kit packing list](images/2026-10-17-thales-kit-parts.jpg)

## Electronics box (3D-printed truck)

The truck in [`hardware/mount/`](../hardware/mount/README.md) holds the motor driver and the Pico board. All screws are **M3**, socket head (hex key 2.5 mm), stainless steel or black steel. The board screws cut their own thread into the printed posts (no inserts needed).

| Part | Qty | Why | Status |
|---|---|---|---|
| Red and black PLA (or PETG) filament | ~120 g of each | Printed parts, see the [print list](../hardware/mount/README.md#parts-to-print). | ✅ |
| M3 × 8 mm socket head screw | 8 | MDD20A (4) and Pico board (4) onto the printed posts. | 🛒 |
| M3 × 10 mm socket head screw | 4 | Truck floor → chassis deck, through the deck's 4 mm holes. | 🛒 |
| M3 nyloc nut (self-locking) | 4 | Under the deck for the 4 deck screws; nyloc so bumps can't loosen them. | 🛒 |
| M3 × 12 mm socket head screw | 4 | Cab → body corner posts. | 🛒 |
| M3 washer | 4 | Under the deck nuts. | 🛒 |

Easiest: one **M3 socket head screw assortment** (M3 × 6 … 20 mm with nuts and washers, about $10–15) covers all of these with spares, and the 2.5 mm hex key usually comes with it.

## Later phases

| Part | Why | Status |
|---|---|---|
| PCA9685 16-channel servo driver | Drives arm servos over I2C. | ⏳ |
| 6 V, 5 A+ UBEC | Separate power for servos. | ⏳ |
| Robotic arm kit / servos | Phase 3 payload. | ⏳ |

## Parts we considered and rejected

| Part | Why not |
|---|---|
| L298N motor driver | ~2 A per channel — far too weak for three motors per side. |
| Cytron MDD10A | Works on flat ground, but little margin when wheels get stuck. |
| Small KCD1 / SparkFun rocker switches as main switch | Rated ~6–16 A **AC**; too weak for 20 A DC. Fine as a control switch for a Pololu MOSFET switch. |
| Pololu #2812 (MP, 8 A) power switch | Too small for skid-steer turns on carpet. Only the HP versions (#2813, #2815) are strong enough. |
| 5×20 mm glass fuse holders | Holders rated ~10–15 A; fine for small circuits, not the main line. |
