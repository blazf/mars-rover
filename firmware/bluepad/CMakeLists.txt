# Mars rover firmware: Xbox controller straight to the Pico 2 W, with Bluepad32.
# Build with ./build.sh (it sets the paths). Based on Bluepad32's examples/pico_w.
cmake_minimum_required(VERSION 3.13)

if(NOT DEFINED PICO_BOARD)
    set(PICO_BOARD "pico2_w")
endif()

if(NOT DEFINED BLUEPAD32_ROOT)
    set(BLUEPAD32_ROOT $ENV{HOME}/pico/bluepad32)
endif()

# BTstack bundled with the Pico SDK
set(BTSTACK_ROOT ${PICO_SDK_PATH}/lib/btstack)

include(pico_sdk_import.cmake)

project(rover C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)
pico_sdk_init()

add_executable(rover src/main.c src/rover.c)

target_include_directories(rover PRIVATE src ${BLUEPAD32_ROOT}/src/components/bluepad32/include)

# btstack_config.h / sdkconfig.h must be visible to libbluepad32 too
include_directories(src)
include_directories(${BTSTACK_ROOT}/3rd-party/bluedroid/encoder/include)
include_directories(${BTSTACK_ROOT}/3rd-party/bluedroid/decoder/include)
include_directories(${BTSTACK_ROOT}/src)

target_link_libraries(rover PUBLIC
    pico_stdlib
    hardware_pwm
    pico_cyw43_arch_none
    pico_btstack_classic
    pico_btstack_cyw43
    bluepad32
)

add_subdirectory(${BLUEPAD32_ROOT}/src/components/bluepad32 libbluepad32)

pico_enable_stdio_usb(rover 1)
pico_enable_stdio_uart(rover 0)
pico_add_extra_outputs(rover)
