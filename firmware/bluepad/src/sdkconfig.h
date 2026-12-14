// Bluepad32 settings (stands in for ESP-IDF's "menuconfig"). Based on the Bluepad32 pico_w example.
#define CONFIG_BLUEPAD32_MAX_DEVICES 1           // one controller drives the rover
#define CONFIG_BLUEPAD32_MAX_ALLOWLIST 4
#define CONFIG_BLUEPAD32_GAP_SECURITY 1
#define CONFIG_BLUEPAD32_ENABLE_BLE_BY_DEFAULT 1 // Xbox Series controllers (firmware 5.15+) use BLE

#define CONFIG_BLUEPAD32_PLATFORM_CUSTOM
#define CONFIG_TARGET_PICO_W

// 1 = errors only, so the USB serial stays clean for mac/drive.py --usb (2 = info, for debugging)
#define CONFIG_BLUEPAD32_LOG_LEVEL 1
