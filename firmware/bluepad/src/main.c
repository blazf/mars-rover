// Mars rover - Xbox controller straight to the Pico 2 W (Bluepad32).
// Start-up only; the drive logic is in rover.c.

#include <btstack_run_loop.h>
#include <pico/cyw43_arch.h>
#include <pico/stdlib.h>
#include <uni.h>

#include "sdkconfig.h"

#ifndef CONFIG_BLUEPAD32_PLATFORM_CUSTOM
#error "Pico W must use BLUEPAD32_PLATFORM_CUSTOM"
#endif

struct uni_platform* rover_platform(void);
void rover_motors_init(void);

int main(void) {
    rover_motors_init();  // first thing: motor pins low, rover stopped
    stdio_init_all();

    if (cyw43_arch_init()) {
        loge("failed to initialise cyw43_arch\n");
        return -1;
    }

    uni_platform_set_custom(rover_platform());
    uni_init(0, NULL);
    btstack_run_loop_execute();  // never returns
    return 0;
}
