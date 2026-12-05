#pragma once

// Board support: pins, panel timings and the hardware bring-up. The target board
// is chosen at build time, not by editing this file:
//
//     idf.py -D NDASH_BOARD=WAVESHARE_S3_LCD5 build
//
// CMake (top-level CMakeLists.txt) then defines exactly one of the macros below,
// and the per-board tables switch on it. GPIO numbers appear only in this file.
//
//   JC8048W550C        JC8048W550C 5inch C-touch
//   WAVESHARE_S3_LCD7  Waveshare ESP32-S3-Touch-LCD-7
//   WAVESHARE_S3_LCD5  Waveshare ESP32-S3-Touch-LCD-5 (800x480)
//   Sunton_S3_LCD7     Sunton ESP32-S3 LCD7
//   OLIMEX_P4_PC       Olimex ESP32-P4-PC + 1600x720 HDMI panel (ESP32-P4; the build target follows the board)

#include <driver/gpio.h>
#include <stdbool.h>
#include <esp_lcd_types.h>

#if (defined(JC8048W550C) + defined(WAVESHARE_S3_LCD7) + defined(WAVESHARE_S3_LCD5) + defined(Sunton_S3_LCD7) + defined(OLIMEX_P4_PC)) != 1
#error "Exactly one board must be selected: idf.py -D NDASH_BOARD=<JC8048W550C|WAVESHARE_S3_LCD7|WAVESHARE_S3_LCD5|Sunton_S3_LCD7|OLIMEX_P4_PC> build"
#endif

#include <esp_lcd_types.h>

#ifdef JC8048W550C

#define LND_LCD_PIN_BACKLIGHT   GPIO_NUM_2

// CAN transceiver pins (TWAI)
#define LND_CAN_RX_PIN      GPIO_NUM_18
#define LND_CAN_TX_PIN      GPIO_NUM_17

// resolution
#define LND_LCD_WIDTH   800U
#define LND_LCD_HEIGHT   480U

#define LND_LCD_PIN_HENABLE     GPIO_NUM_40
#define LND_LCD_PIN_VSYNC       GPIO_NUM_41
#define LND_LCD_PIN_HSYNC       GPIO_NUM_39
#define LND_LCD_PIN_PCLK        GPIO_NUM_42

// RGB565 data pins
#define LND_LCD_PIN_DATA_R0     GPIO_NUM_45
#define LND_LCD_PIN_DATA_R1     GPIO_NUM_48
#define LND_LCD_PIN_DATA_R2     GPIO_NUM_47
#define LND_LCD_PIN_DATA_R3     GPIO_NUM_21
#define LND_LCD_PIN_DATA_R4     GPIO_NUM_14

#define LND_LCD_PIN_DATA_G0     GPIO_NUM_5
#define LND_LCD_PIN_DATA_G1     GPIO_NUM_6
#define LND_LCD_PIN_DATA_G2     GPIO_NUM_7
#define LND_LCD_PIN_DATA_G3     GPIO_NUM_15
#define LND_LCD_PIN_DATA_G4     GPIO_NUM_16
#define LND_LCD_PIN_DATA_G5     GPIO_NUM_4

#define LND_LCD_PIN_DATA_B0     GPIO_NUM_8
#define LND_LCD_PIN_DATA_B1     GPIO_NUM_3
#define LND_LCD_PIN_DATA_B2     GPIO_NUM_46
#define LND_LCD_PIN_DATA_B3     GPIO_NUM_9
#define LND_LCD_PIN_DATA_B4     GPIO_NUM_1

// timing and polarity
#define LND_LCD_FREQ                16000000U
#define LND_LCD_PCLK_ACTIVE_NEG     1
#define LND_LCD_DE_IDLE_HIGH        1
#define LND_LCD_PCLK_IDLE_HIGH      1

#define LND_LCD_HSYNC_POLARITY      0
#define LND_LCD_HSYNC_FRONT_PORCH   8
#define LND_LCD_HSYNC_PULSE_WIDTH   4
#define LND_LCD_HSYNC_BACK_PORCH    8

#define LND_LCD_VSYNC_POLARITY      0
#define LND_LCD_VSYNC_FRONT_PORCH   8
#define LND_LCD_VSYNC_PULSE_WIDTH   4
#define LND_LCD_VSYNC_BACK_PORCH    8

// touch
#define LND_TOUCH_XMAX  LND_LCD_WIDTH - 1
#define LND_TOUCH_YMAX  LND_LCD_HEIGHT - 1

#define LND_TOUCH_PIN_INT   GPIO_NUM_NC
#define LND_TOUCH_PIN_RST   GPIO_NUM_38
#define LND_TOUCH_PIN_SDA   GPIO_NUM_19
#define LND_TOUCH_PIN_SCL   GPIO_NUM_20

#define LND_TOUCH_FREQ      400000U
#define LND_TOUCH_ROTATION  0

// JC8048W550C end

#elif defined(WAVESHARE_S3_LCD7)

#define LND_LCD_PIN_BACKLIGHT   GPIO_NUM_6

// CAN transceiver pins (TWAI)
#define LND_CAN_RX_PIN      GPIO_NUM_19
#define LND_CAN_TX_PIN      GPIO_NUM_20

// resolution
#define LND_LCD_WIDTH   800U
#define LND_LCD_HEIGHT   480U

#define LND_LCD_PIN_HENABLE     GPIO_NUM_5
#define LND_LCD_PIN_VSYNC       GPIO_NUM_3
#define LND_LCD_PIN_HSYNC       GPIO_NUM_46
#define LND_LCD_PIN_PCLK        GPIO_NUM_7

// RGB565 data pins
#define LND_LCD_PIN_DATA_R0     GPIO_NUM_1
#define LND_LCD_PIN_DATA_R1     GPIO_NUM_2
#define LND_LCD_PIN_DATA_R2     GPIO_NUM_42
#define LND_LCD_PIN_DATA_R3     GPIO_NUM_41
#define LND_LCD_PIN_DATA_R4     GPIO_NUM_40

#define LND_LCD_PIN_DATA_G0     GPIO_NUM_39
#define LND_LCD_PIN_DATA_G1     GPIO_NUM_0
#define LND_LCD_PIN_DATA_G2     GPIO_NUM_45
#define LND_LCD_PIN_DATA_G3     GPIO_NUM_48
#define LND_LCD_PIN_DATA_G4     GPIO_NUM_47
#define LND_LCD_PIN_DATA_G5     GPIO_NUM_21

#define LND_LCD_PIN_DATA_B0     GPIO_NUM_14
#define LND_LCD_PIN_DATA_B1     GPIO_NUM_38
#define LND_LCD_PIN_DATA_B2     GPIO_NUM_18
#define LND_LCD_PIN_DATA_B3     GPIO_NUM_17
#define LND_LCD_PIN_DATA_B4     GPIO_NUM_10

// timing and polarity
#define LND_LCD_FREQ                12000000U
#define LND_LCD_PCLK_ACTIVE_NEG     1
#define LND_LCD_DE_IDLE_HIGH        1
#define LND_LCD_PCLK_IDLE_HIGH      1

#define LND_LCD_HSYNC_POLARITY      0
#define LND_LCD_HSYNC_FRONT_PORCH   8
#define LND_LCD_HSYNC_PULSE_WIDTH   4
#define LND_LCD_HSYNC_BACK_PORCH    8

#define LND_LCD_VSYNC_POLARITY      0
#define LND_LCD_VSYNC_FRONT_PORCH   8
#define LND_LCD_VSYNC_PULSE_WIDTH   4
#define LND_LCD_VSYNC_BACK_PORCH    8

// touch
#define LND_TOUCH_XMAX  LND_LCD_WIDTH - 1
#define LND_TOUCH_YMAX  LND_LCD_HEIGHT - 1

#define LND_TOUCH_PIN_INT   GPIO_NUM_NC
#define LND_TOUCH_PIN_RST   GPIO_NUM_NC
#define LND_TOUCH_PIN_SDA   GPIO_NUM_8
#define LND_TOUCH_PIN_SCL   GPIO_NUM_9

#define LND_TOUCH_FREQ      400000U
#define LND_TOUCH_ROTATION  0

// WAVESHARE_S3_LCD7 end

#elif defined(WAVESHARE_S3_LCD5)

#define LND_LCD_PIN_BACKLIGHT   GPIO_NUM_6

// CAN transceiver pins (TWAI)
#define LND_CAN_RX_PIN      GPIO_NUM_16
#define LND_CAN_TX_PIN      GPIO_NUM_15

// resolution
#define LND_LCD_WIDTH   800U
#define LND_LCD_HEIGHT   480U

#define LND_LCD_PIN_HENABLE     GPIO_NUM_5
#define LND_LCD_PIN_VSYNC       GPIO_NUM_3
#define LND_LCD_PIN_HSYNC       GPIO_NUM_46
#define LND_LCD_PIN_PCLK        GPIO_NUM_7

// RGB565 data pins
#define LND_LCD_PIN_DATA_R0     GPIO_NUM_1
#define LND_LCD_PIN_DATA_R1     GPIO_NUM_2
#define LND_LCD_PIN_DATA_R2     GPIO_NUM_42
#define LND_LCD_PIN_DATA_R3     GPIO_NUM_41
#define LND_LCD_PIN_DATA_R4     GPIO_NUM_40

#define LND_LCD_PIN_DATA_G0     GPIO_NUM_39
#define LND_LCD_PIN_DATA_G1     GPIO_NUM_0
#define LND_LCD_PIN_DATA_G2     GPIO_NUM_45
#define LND_LCD_PIN_DATA_G3     GPIO_NUM_48
#define LND_LCD_PIN_DATA_G4     GPIO_NUM_47
#define LND_LCD_PIN_DATA_G5     GPIO_NUM_21

#define LND_LCD_PIN_DATA_B0     GPIO_NUM_14
#define LND_LCD_PIN_DATA_B1     GPIO_NUM_38
#define LND_LCD_PIN_DATA_B2     GPIO_NUM_18
#define LND_LCD_PIN_DATA_B3     GPIO_NUM_17
#define LND_LCD_PIN_DATA_B4     GPIO_NUM_10

// timing and polarity
#define LND_LCD_FREQ                16000000U
#define LND_LCD_PCLK_ACTIVE_NEG     1
#define LND_LCD_DE_IDLE_HIGH        1
#define LND_LCD_PCLK_IDLE_HIGH      1

#define LND_LCD_HSYNC_POLARITY      0
#define LND_LCD_HSYNC_FRONT_PORCH   8
#define LND_LCD_HSYNC_PULSE_WIDTH   4
#define LND_LCD_HSYNC_BACK_PORCH    8

#define LND_LCD_VSYNC_POLARITY      0
#define LND_LCD_VSYNC_FRONT_PORCH   12
#define LND_LCD_VSYNC_PULSE_WIDTH   4
#define LND_LCD_VSYNC_BACK_PORCH    8

// touch
#define LND_TOUCH_XMAX  LND_LCD_WIDTH - 1
#define LND_TOUCH_YMAX  LND_LCD_HEIGHT - 1

#define LND_TOUCH_PIN_INT   GPIO_NUM_NC
#define LND_TOUCH_PIN_RST   GPIO_NUM_NC
#define LND_TOUCH_PIN_SDA   GPIO_NUM_8
#define LND_TOUCH_PIN_SCL   GPIO_NUM_9

#define LND_TOUCH_FREQ      400000U
#define LND_TOUCH_ROTATION  0

// WAVESHARE_S3_LCD5 end

#elif defined(Sunton_S3_LCD7)

#define LND_LCD_PIN_BACKLIGHT   GPIO_NUM_2

// CAN transceiver pins (TWAI)
#define LND_CAN_RX_PIN      GPIO_NUM_17
#define LND_CAN_TX_PIN      GPIO_NUM_18

// resolution
#define LND_LCD_WIDTH   800U
#define LND_LCD_HEIGHT   480U

#define LND_LCD_PIN_HENABLE     GPIO_NUM_41
#define LND_LCD_PIN_VSYNC       GPIO_NUM_40
#define LND_LCD_PIN_HSYNC       GPIO_NUM_39
#define LND_LCD_PIN_PCLK        GPIO_NUM_42

// RGB565 data pins
#define LND_LCD_PIN_DATA_R0     GPIO_NUM_14
#define LND_LCD_PIN_DATA_R1     GPIO_NUM_21
#define LND_LCD_PIN_DATA_R2     GPIO_NUM_47
#define LND_LCD_PIN_DATA_R3     GPIO_NUM_48
#define LND_LCD_PIN_DATA_R4     GPIO_NUM_45

#define LND_LCD_PIN_DATA_G0     GPIO_NUM_9
#define LND_LCD_PIN_DATA_G1     GPIO_NUM_46
#define LND_LCD_PIN_DATA_G2     GPIO_NUM_3
#define LND_LCD_PIN_DATA_G3     GPIO_NUM_8
#define LND_LCD_PIN_DATA_G4     GPIO_NUM_16
#define LND_LCD_PIN_DATA_G5     GPIO_NUM_1

#define LND_LCD_PIN_DATA_B0     GPIO_NUM_15
#define LND_LCD_PIN_DATA_B1     GPIO_NUM_7
#define LND_LCD_PIN_DATA_B2     GPIO_NUM_6
#define LND_LCD_PIN_DATA_B3     GPIO_NUM_5
#define LND_LCD_PIN_DATA_B4     GPIO_NUM_4

// timing and polarity
#define LND_LCD_FREQ                14000000U
#define LND_LCD_PCLK_ACTIVE_NEG     1
#define LND_LCD_DE_IDLE_HIGH        0
#define LND_LCD_PCLK_IDLE_HIGH      0

#define LND_LCD_HSYNC_POLARITY      0
#define LND_LCD_HSYNC_FRONT_PORCH   20
#define LND_LCD_HSYNC_PULSE_WIDTH   30
#define LND_LCD_HSYNC_BACK_PORCH    16

#define LND_LCD_VSYNC_POLARITY      0
#define LND_LCD_VSYNC_FRONT_PORCH   22
#define LND_LCD_VSYNC_PULSE_WIDTH   13
#define LND_LCD_VSYNC_BACK_PORCH    10

// touch
#define LND_TOUCH_XMAX  LND_LCD_WIDTH - 1
#define LND_TOUCH_YMAX  LND_LCD_HEIGHT - 1

#define LND_TOUCH_PIN_INT   GPIO_NUM_NC
#define LND_TOUCH_PIN_RST   GPIO_NUM_38
#define LND_TOUCH_PIN_SDA   GPIO_NUM_19
#define LND_TOUCH_PIN_SCL   GPIO_NUM_20

#define LND_TOUCH_FREQ      400000U
#define LND_TOUCH_ROTATION  0

// Sunton_S3_LCD7 end

#elif defined(OLIMEX_P4_PC)

// Olimex ESP32-P4-PC (ESP32-P4, rev 1.x silicon) driving a 1600x720 HDMI bar panel (Waveshare
// 10.4HP-CAPQLED) through the on-board LT8912B MIPI-DSI -> HDMI bridge. No Wi-Fi on this chip.
// GPIO numbers of the CAN transceiver are the ones wired on the EXT1 header in the p4_production_test
// project (pins 9/10); the rest follow Olimex's board demo.

#define LND_LCD_DSI 1  // MIPI-DSI display (board_p4.c), not the RGB panel of the S3 boards

// CAN transceiver pins (TWAI), EXT1 pins 9 / 10
#define LND_CAN_RX_PIN      GPIO_NUM_16
#define LND_CAN_TX_PIN      GPIO_NUM_15

// resolution
#define LND_LCD_WIDTH   1600U
#define LND_LCD_HEIGHT  720U

// HDMI timing: LND_HDMI_TIMING_60HZ (blanking trimmed to land on 60 Hz with the P4's 80 MHz clock) or
// LND_HDMI_TIMING_VENDOR (the panel vendor's blanking, 55.8 Hz), if the panel does not lock onto the first.
#define LND_HDMI_TIMING_60HZ   0
#define LND_HDMI_TIMING_VENDOR 1
#define LND_HDMI_TIMING        LND_HDMI_TIMING_60HZ

// MIPI-DSI: 2 lanes; 1600x720 RGB888 at 80 MHz needs >= 960 Mbit/s per lane, 1200 leaves headroom.
#define LND_DSI_LANES          2
#define LND_DSI_LANE_MBPS      1200
#define LND_DSI_PHY_LDO_CHAN   3     // LDO_VO3 powers VDD_MIPI_DPHY
#define LND_DSI_PHY_LDO_MV     2500

// I2C bus of the LT8912B (and the audio codec)
#define LND_I2C_PORT        1
#define LND_I2C_PIN_SDA     GPIO_NUM_7
#define LND_I2C_PIN_SCL     GPIO_NUM_8
#define LND_I2C_FREQ        400000U

// microSD: SDMMC slot 0, 4-bit, on its IO MUX pins (CLK 43, CMD 44, D0-D3 39-42). The card's supply is
// switched by LND_SD_PIN_PWR (low = on), its IO domain is fed by the P4's on-chip LDO channel 4.
#define LND_SD_PIN_PWR      GPIO_NUM_45
#define LND_SD_LDO_CHAN     4
#define LND_SD_FREQ_KHZ     20000

// The USB hub's reset line. The panel's touch is a USB HID device behind the hub (usb_touch_p4.c).
#define LND_USB_HUB_RST_PIN GPIO_NUM_21

// Ethernet: the P4's EMAC in RMII mode to an IP101 PHY (address 1), the PHY's 50 MHz clock into GPIO50.
// Pins as in Olimex's board demo and the board's schematic (Rev. D).
#define LND_ETH_PHY_ADDR    1
#define LND_ETH_PIN_PHY_RST GPIO_NUM_51
#define LND_ETH_PIN_MDC     GPIO_NUM_31
#define LND_ETH_PIN_MDIO    GPIO_NUM_52
#define LND_ETH_PIN_REF_CLK GPIO_NUM_50
#define LND_ETH_PIN_TX_EN   GPIO_NUM_49
#define LND_ETH_PIN_TXD0    GPIO_NUM_34
#define LND_ETH_PIN_TXD1    GPIO_NUM_35
#define LND_ETH_PIN_CRS_DV  GPIO_NUM_28
#define LND_ETH_PIN_RXD0    GPIO_NUM_29
#define LND_ETH_PIN_RXD1    GPIO_NUM_30

// The button. The board's BOOT button sits on GPIO35, which is also the Ethernet's RMII_TXD1 (same net on
// the schematic): once Ethernet runs the pin carries transmit data and cannot be read as a button (do not
// press BOOT while the dash runs). The button is an external one between GPIO14 (EXT1 header) and GND,
// as in the p4_production_test project; another free GPIO can be set from the web page.
#define LND_BTN_BOOT_PIN    GPIO_NUM_14

// Lamp inputs: the car's lamp circuits through optocouplers (one channel each, PC817 or similar) on the
// EXT1 header, as in the p4_production_test project. The pin sits high on its pull-up and goes low while
// the lamp is on. Each becomes a signal (0 / 1) for the lamp widgets; GPIO47 / 48 (EXT1 19 / 20) are free.
#define LND_LAMP_INPUTS                                                            \
  {                                                                                \
    {GPIO_NUM_17, "turn_l"},       /* left indicator, EXT1 pin 11 */               \
    {GPIO_NUM_18, "turn_r"},       /* right indicator, EXT1 pin 12 */              \
    {GPIO_NUM_19, "headlights"},   /* headlights, EXT1 pin 13 */                   \
    {GPIO_NUM_33, "high_beam"},    /* high beam, EXT1 pin 16 */                    \
    {GPIO_NUM_46, "brake_sw"},     /* handbrake / brake warning switch, EXT1 18 */ \
  }

// OLIMEX_P4_PC end

#else
#error "Unknown board - build with: idf.py -D NDASH_BOARD=<board> build (see common/board/board.h)"
#endif

#ifndef LND_LCD_DSI
#define LND_LCD_DSI 0  // the RGB panel of the S3 boards
#endif

// BOOT button (GPIO0 on the S3 boards). Pulled up, closes to GND. Do not hold it
// at power-on: it is the strapping pin that selects the download mode.
#ifndef LND_BTN_BOOT_PIN
#define LND_BTN_BOOT_PIN GPIO_NUM_0
#endif

// 1 where GPIO0 is also an RGB data line of the panel (the Waveshare boards: G1). The BOOT button works there, but
// while the picture is drawn the pin also shows its data: brief false "presses" are possible. Fine for the holds
// (access point, password reset), not for a short press, so the BOOT button does not step the brightness there.
#if defined(WAVESHARE_S3_LCD7) || defined(WAVESHARE_S3_LCD5)
#define LND_BTN_BOOT_SHARED_WITH_LCD 1
#else
#define LND_BTN_BOOT_SHARED_WITH_LCD 0
#endif

// Two full-screen frame buffers in PSRAM: esp_lvgl_port renders into one in
// "direct mode" while the other is on screen and swaps them at VSYNC, which is
// what makes the picture tear-free. The same buffers are LVGL's draw buffers, so
// no internal RAM is spent on them. Every board: the RGB panels of the S3 boards
// (800x480 RGB565, 750 KB each) and the DPI panel of the P4 board (1600x720
// RGB888, 3.3 MB each).
#define LND_LCD_NUM_FBS 2

// Number of scanlines held in the RGB peripheral's internal-SRAM bounce buffer
// (refilled from the PSRAM frame buffer). It keeps the picture stable when PSRAM
// is busy with something else.
#define LND_BOUNCE_BUFFER_LINES 16

// ---- microSD card (SPI mode) -----------------------------------------------------------------------
// The card slot of every S3 board: MOSI / MISO / SCK on the GPIOs below, chip select on a GPIO
// (LND_SD_PIN_CS) or, on the Waveshare boards, on the CH422G expander (LND_CH422G_IO_SD_CS). The pins
// are not used by anything else on these boards. Not checked against the schematics of the JC8048W550C
// and Sunton boards: confirm on the first card.
#if !LND_LCD_DSI
#define LND_SD_PIN_MOSI GPIO_NUM_11
#define LND_SD_PIN_SCK  GPIO_NUM_12
#define LND_SD_PIN_MISO GPIO_NUM_13
#define LND_SD_FREQ_KHZ 20000
#if !defined(WAVESHARE_S3_LCD7) && !defined(WAVESHARE_S3_LCD5)
#define LND_SD_PIN_CS   GPIO_NUM_10
#endif
#endif  // !LND_LCD_DSI (the P4 board's card is on the SDMMC host, see its block above)

#ifdef __cplusplus
extern "C" {
#endif

// Hardware bring-up: I2C bus, IO expander (Waveshare boards), backlight, RGB panel
// and GT911 touch on the S3 boards; I2C, MIPI-DSI and the LT8912B HDMI bridge on the
// P4 board. The panel is created but nothing is drawn: LVGL is attached to it by the
// ui task.
void lnd_board_init(void);

// The panel handle for esp_lvgl_port.
esp_lcd_panel_handle_t lnd_board_lcd_panel(void);

// Touch, for the gestures (tasks/touch). lnd_board_touch_present(): false when there is none - on the S3
// boards the GT911 did not answer (the UI then simply has no touch); on the P4 board it is true as long as
// the USB host runs, the panel can be plugged in any time. lnd_board_touch_read(): one read, true - a finger
// is down at (x, y), screen px.
bool lnd_board_touch_present(void);
bool lnd_board_touch_read(int *x, int *y);

// Lamp inputs (LND_LAMP_INPUTS of the board; none on the S3 boards): the number of them, and for each the
// signal it feeds and whether its lamp is on right now (not debounced; the pins are set up by lnd_board_init).
typedef struct {
  gpio_num_t gpio;
  const char *signal;
} lnd_lamp_input_t;
int lnd_board_lamp_input_count(void);
const char *lnd_board_lamp_input_signal(int i);
bool lnd_board_lamp_input_on(int i);
void lnd_board_lamp_inputs_init(void);       // called by lnd_board_init
bool lnd_board_lamp_input_pin(int gpio);     // the pin is a lamp input (refused for the button)

// 1 when the backlight can be dimmed. The Waveshare 5" has only the on/off switch (EXIO2 of the CH422G),
// no brightness control: swipes, the button and the web page leave the brightness alone there.
// None on the HDMI panel of the P4 board either: the monitor runs its own backlight.
#if defined(WAVESHARE_S3_LCD5) || defined(OLIMEX_P4_PC)
#define LND_HAS_BRIGHTNESS 0
#else
#define LND_HAS_BRIGHTNESS 1
#endif

// Backlight duty, LND_BACKLIGHT_MIN..255 (values outside are clamped).
#define LND_BACKLIGHT_MIN 55
#define LND_BACKLIGHT_MAX 255
void lnd_board_backlight_set(int duty);
int lnd_board_backlight_get(void);

// Backlight in percent, 0..100 mapped onto LND_BACKLIGHT_MIN..LND_BACKLIGHT_MAX.
void lnd_board_backlight_set_pct(int pct);
int lnd_board_backlight_get_pct(void);

// The microSD card. Mounts a FAT32 card at mount_path; a card that is not FAT32 is not formatted.
// ESP_ERR_* when there is no card or it does not answer. Not for the LVGL task: it blocks on the card.
esp_err_t lnd_board_sd_mount(const char *mount_path);
void lnd_board_sd_unmount(void);
bool lnd_board_sd_present(void);                                   // the mounted card still answers
esp_err_t lnd_board_sd_space(uint64_t *total_kb, uint64_t *free_kb);

// Is the BOOT button pressed right now.
bool lnd_board_btn_pressed(void);

// The button is LND_BTN_BOOT_PIN until another pin is set (from the settings). A pin the board itself uses (panel, touch,
// CAN, SD, backlight), the chip (flash, PSRAM, USB) or that does not exist is refused; the BOOT pin is always allowed.
bool lnd_board_pin_reserved(int gpio);
bool lnd_board_btn_set_pin(int gpio);  // false: refused, the pin stays; 0 = the board's button (LND_BTN_BOOT_PIN)
int lnd_board_btn_get_pin(void);

#ifdef __cplusplus
} /*extern "C"*/
#endif
