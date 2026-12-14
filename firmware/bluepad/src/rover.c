// Mars rover drive logic: Xbox controller (Bluepad32) or USB text commands -> MDD20A.
//
// Controller:
//   left stick       drive (up/down = speed, left/right = turn)
//   hold RB          turbo (double speed, at most 100 %)
//   hold B           stop
//   D-pad up/down    speed level 20 / 35 / 50 / 75 / 100 % (starts at 20 % every power-up)
//
// USB serial (same as the MicroPython firmware, used by mac/drive.py --usb
// when no controller is connected to the Pico):
//   D <left> <right>   drive, each side -100..100     S   stop     P   ping -> PONG
//   F                  forget paired controllers
//
// Safety: motors start stopped; the rover stops at once when the controller
// disconnects (out of range: about 0.7 s), and USB commands have a 300 ms watchdog.
//
// LED: blinking = waiting for a controller, solid = controller connected.
// MDD20A truth table: PWM low = brake, PWM high + DIR low = forward, high + DIR high = backward.

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <btstack_run_loop.h>
#include <hardware/clocks.h>
#include <hardware/gpio.h>
#include <hardware/pwm.h>
#include <pico/cyw43_arch.h>
#include <pico/stdlib.h>
#include <uni.h>

#include "sdkconfig.h"

// Pico pin -> MDD20A input (see docs/wiring.md)
#define PIN_PWM1 2  // left speed
#define PIN_DIR1 3  // left direction
#define PIN_PWM2 6  // right speed
#define PIN_DIR2 7  // right direction
#define PWM_HZ 20000

#define TICK_MS 20
#define RAMP_STEP 10       // max speed change (%) per tick: 0 -> 100 % in 0.2 s
#define USB_WATCHDOG_MS 300
#define DEADZONE 0.12f
#define AXIS_MAX 512.0f    // Bluepad32 sticks: -512 .. 511, up = negative

static const int LEVELS[] = {20, 35, 50, 75, 100};
#define N_LEVELS (int)(sizeof(LEVELS) / sizeof(LEVELS[0]))

static uint16_t pwm_wrap;
static int target[2], current[2];
static int level = 0;
static uni_hid_device_t* pad = NULL;
static uint8_t last_dpad = 0;
static uint32_t last_usb_cmd = 0;
static bool usb_driving = false;
static char line[32];
static int line_len = 0;
static btstack_timer_source_t tick_timer;

// ---------- motors ----------

static void pwm_pin_init(uint pin) {
    gpio_init(pin);  // plain output, low, until PWM takes over
    gpio_put(pin, 0);
    gpio_set_dir(pin, GPIO_OUT);
    uint slice = pwm_gpio_to_slice_num(pin);
    pwm_set_clkdiv(slice, 1.0f);
    pwm_set_wrap(slice, pwm_wrap);
    pwm_set_gpio_level(pin, 0);
    pwm_set_enabled(slice, true);
    gpio_set_function(pin, GPIO_FUNC_PWM);
}

void rover_motors_init(void) {
    gpio_init(PIN_DIR1);
    gpio_set_dir(PIN_DIR1, GPIO_OUT);
    gpio_put(PIN_DIR1, 0);
    gpio_init(PIN_DIR2);
    gpio_set_dir(PIN_DIR2, GPIO_OUT);
    gpio_put(PIN_DIR2, 0);
    pwm_wrap = (uint16_t)(clock_get_hz(clk_sys) / PWM_HZ - 1);
    pwm_pin_init(PIN_PWM1);
    pwm_pin_init(PIN_PWM2);
}

static void apply(uint pwm_pin, uint dir_pin, int speed) {
    gpio_put(dir_pin, speed < 0);
    pwm_set_gpio_level(pwm_pin, (uint16_t)((uint32_t)abs(speed) * (pwm_wrap + 1) / 100));
}

static void stop_now(void) {
    target[0] = target[1] = 0;
    current[0] = current[1] = 0;
    apply(PIN_PWM1, PIN_DIR1, 0);
    apply(PIN_PWM2, PIN_DIR2, 0);
}

static int clamp100(int v) { return v < -100 ? -100 : (v > 100 ? 100 : v); }

static int ramp(int cur, int tgt) {
    if (tgt > cur) return cur + RAMP_STEP < tgt ? cur + RAMP_STEP : tgt;
    return cur - RAMP_STEP > tgt ? cur - RAMP_STEP : tgt;
}

// ---------- controller ----------

static float stick(int32_t v) {
    float f = v / AXIS_MAX;
    if (f > 1.0f) f = 1.0f;
    if (f < -1.0f) f = -1.0f;
    return (f > -DEADZONE && f < DEADZONE) ? 0.0f : f;
}

static void rumble(uni_hid_device_t* d, uint16_t ms) {
    if (d && d->report_parser.play_dual_rumble)
        d->report_parser.play_dual_rumble(d, 0, ms, 128, 64);
}

static void drive_from_gamepad(uni_hid_device_t* d, const uni_gamepad_t* gp) {
    // D-pad: change speed level on press (not while held)
    uint8_t pressed = gp->dpad & ~last_dpad;
    last_dpad = gp->dpad;
    if ((pressed & DPAD_UP) && level < N_LEVELS - 1) { level++; rumble(d, 80); }
    if ((pressed & DPAD_DOWN) && level > 0) { level--; rumble(d, 80); }

    if (gp->buttons & BUTTON_B) {
        target[0] = target[1] = 0;
        return;
    }
    int max_speed = LEVELS[level];
    if (gp->buttons & BUTTON_SHOULDER_R) max_speed = max_speed * 2 > 100 ? 100 : max_speed * 2;

    // Arcade drive, same as mac/drive.py
    float throttle = -stick(gp->axis_y);
    float turn = -stick(gp->axis_x);  // flipped: the rover turned the wrong way
    float l = throttle + turn, r = throttle - turn;
    float biggest = 1.0f;
    if (l > biggest || -l > biggest) biggest = l < 0 ? -l : l;
    if (r > biggest || -r > biggest) biggest = r < 0 ? -r : r;
    target[0] = clamp100((int)(l / biggest * max_speed + (l >= 0 ? 0.5f : -0.5f)));
    target[1] = clamp100((int)(r / biggest * max_speed + (r >= 0 ? 0.5f : -0.5f)));
}

// ---------- USB serial ----------

static void handle_line(char* s) {
    if (s[0] == 'P') {
        printf("PONG\n");
    } else if (s[0] == 'S') {
        usb_driving = false;
        if (!pad) stop_now();
    } else if (s[0] == 'F') {
        uni_bt_del_keys_unsafe();
        printf("Forgot paired controllers\n");
    } else if (s[0] == 'D' && !pad) {  // a connected controller wins over USB
        int l, r;
        if (sscanf(s + 1, "%d %d", &l, &r) == 2) {
            target[0] = clamp100(l);
            target[1] = clamp100(r);
            last_usb_cmd = to_ms_since_boot(get_absolute_time());
            usb_driving = true;
        }
    }
}

static void read_usb(void) {
    int c;
    while ((c = getchar_timeout_us(0)) != PICO_ERROR_TIMEOUT) {
        if (c == '\n' || c == '\r') {
            line[line_len] = 0;
            if (line_len) handle_line(line);
            line_len = 0;
        } else if (line_len < (int)sizeof(line) - 1) {
            line[line_len++] = (char)c;
        }
    }
}

// ---------- 20 ms tick ----------

static void tick(btstack_timer_source_t* ts) {
    uint32_t now = to_ms_since_boot(get_absolute_time());
    read_usb();
    if (!pad && usb_driving && now - last_usb_cmd > USB_WATCHDOG_MS) {
        usb_driving = false;
        stop_now();  // stop at once, no ramp
    }
    current[0] = ramp(current[0], target[0]);
    current[1] = ramp(current[1], target[1]);
    apply(PIN_PWM1, PIN_DIR1, current[0]);
    apply(PIN_PWM2, PIN_DIR2, current[1]);
    cyw43_arch_gpio_put(CYW43_WL_GPIO_LED_PIN, pad ? 1 : (now / 500) % 2);

    btstack_run_loop_set_timer(ts, TICK_MS);
    btstack_run_loop_add_timer(ts);
}

// ---------- Bluepad32 platform callbacks ----------

static void on_init(int argc, const char** argv) {
    ARG_UNUSED(argc);
    ARG_UNUSED(argv);
}

static void on_init_complete(void) {
    uni_bt_start_scanning_and_autoconnect_unsafe();  // keeps stored pairings
    btstack_run_loop_set_timer_handler(&tick_timer, tick);
    btstack_run_loop_set_timer(&tick_timer, TICK_MS);
    btstack_run_loop_add_timer(&tick_timer);
    printf("Rover ready\n");
}

static uni_error_t on_device_discovered(bd_addr_t addr, const char* name, uint16_t cod, uint8_t rssi) {
    ARG_UNUSED(addr);
    ARG_UNUSED(name);
    ARG_UNUSED(cod);
    ARG_UNUSED(rssi);
    return UNI_ERROR_SUCCESS;
}

static void on_device_connected(uni_hid_device_t* d) { ARG_UNUSED(d); }

static void on_device_disconnected(uni_hid_device_t* d) {
    if (d == pad) {
        pad = NULL;
        last_dpad = 0;
        stop_now();
        printf("Controller disconnected - stopped\n");
    }
}

static uni_error_t on_device_ready(uni_hid_device_t* d) {
    if (pad) return UNI_ERROR_NO_SLOTS;
    pad = d;
    usb_driving = false;
    stop_now();
    rumble(d, 300);
    printf("Controller connected\n");
    return UNI_ERROR_SUCCESS;
}

static void on_controller_data(uni_hid_device_t* d, uni_controller_t* ctl) {
    if (d != pad || ctl->klass != UNI_CONTROLLER_CLASS_GAMEPAD) return;
    drive_from_gamepad(d, &ctl->gamepad);
}

static const uni_property_t* get_property(uni_property_idx_t idx) {
    ARG_UNUSED(idx);
    return NULL;
}

static void on_oob_event(uni_platform_oob_event_t event, void* data) {
    ARG_UNUSED(event);
    ARG_UNUSED(data);
}

struct uni_platform* rover_platform(void) {
    static struct uni_platform plat = {
        .name = "Mars rover",
        .init = on_init,
        .on_init_complete = on_init_complete,
        .on_device_discovered = on_device_discovered,
        .on_device_connected = on_device_connected,
        .on_device_disconnected = on_device_disconnected,
        .on_device_ready = on_device_ready,
        .on_oob_event = on_oob_event,
        .on_controller_data = on_controller_data,
        .get_property = get_property,
    };
    return &plat;
}
