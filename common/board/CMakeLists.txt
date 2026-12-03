# The hardware code depends on the chip, which the board picks (top-level CMakeLists.txt):
# board.c + ch422g.c for the ESP32-S3 boards, board_p4.c + usb_touch_p4.c for the ESP32-P4 board.
if(IDF_TARGET STREQUAL "esp32p4")
    idf_component_register(SRCS "board_common.c" "board_p4.c" "usb_touch_p4.c"
                        INCLUDE_DIRS "."
                        REQUIRES esp_driver_gpio esp_lcd
                        PRIV_REQUIRES esp_driver_i2c esp_driver_sdmmc esp_hw_support esp_hal_usb fatfs sdmmc vfs
                                      espressif__usb espressif__usb_host_hid)
else()
    idf_component_register(SRCS "board_common.c" "board.c" "ch422g.c"
                        INCLUDE_DIRS "."
                        REQUIRES esp_driver_gpio esp_lcd
                        PRIV_REQUIRES esp_lcd_touch esp_driver_i2c esp_driver_ledc esp_driver_spi esp_driver_sdspi fatfs sdmmc vfs)
endif()

# The target board reaches the code (and the components that include board.h) from
# the NDASH_BOARD build option in the top-level CMakeLists.txt:
#   <BOARD>=1          exactly one of JC8048W550C / WAVESHARE_S3_LCD7 / WAVESHARE_S3_LCD5 /
#                      Sunton_S3_LCD7 / OLIMEX_P4_PC, what board.h switches on
#   NDASH_BOARD_NAME   board name string, printed at boot
target_compile_definitions(${COMPONENT_LIB} PUBLIC
    "${NDASH_BOARD}=1"
    "NDASH_BOARD_NAME=\"${NDASH_BOARD}\""
)
