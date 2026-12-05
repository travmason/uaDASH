// Board bring-up for the ESP32-P4 boards (OLIMEX_P4_PC): HDMI through the on-board LT8912B
// MIPI-DSI bridge, the microSD card on the SDMMC host, the BOOT button. Common parts (button,
// backlight percent) are in board_common.c; the ESP32-S3 boards are in board.c.
//
// The display timing, DSI link and cache settings are the ones that ran on the board in the
// p4_production_test project. The buffering is uaDASH's own, as on the S3 boards: two RGB888 frame
// buffers in PSRAM that LVGL draws into directly and that are swapped at VSYNC (ui_task.c).

#include "board.h"
#include "usb_touch_p4.h"

#include <driver/gpio.h>
#include <driver/i2c_master.h>
#include <driver/sdmmc_host.h>
#include <esp_check.h>
#include <esp_lcd_lt8912b.h>
#include <esp_lcd_mipi_dsi.h>
#include <esp_lcd_panel_io.h>
#include <esp_lcd_panel_ops.h>
#include <esp_ldo_regulator.h>
#include <esp_log.h>
#include <esp_vfs_fat.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <sd_pwr_ctrl_by_on_chip_ldo.h>
#include <sdmmc_cmd.h>
#include <string.h>

static const char *TAG = "board";

static esp_lcd_panel_handle_t s_panel = NULL;
static i2c_master_bus_handle_t s_i2c_bus = NULL;
static esp_ldo_channel_handle_t s_dsi_phy_ldo = NULL;

// There is no backlight to drive: the HDMI monitor has its own. The value is only remembered.
static int s_backlight = LND_BACKLIGHT_MAX;

esp_lcd_panel_handle_t lnd_board_lcd_panel(void)
{
  return s_panel;
}

bool lnd_board_touch_present(void)
{
  return true;  // the USB host runs; the panel may be plugged in later
}

bool lnd_board_touch_read(int *x, int *y)
{
  return lnd_usb_touch_read(x, y);
}

// ---------------------------------------------------------------------------
// HDMI: MIPI-DSI -> LT8912B
// ---------------------------------------------------------------------------

// LND_HDMI_TIMING_* (board.h): the trimmed 60 Hz timing (default) or the panel vendor's blanking.
// The P4 makes its DPI clock as PLL_F240M / N, so 80 MHz (N = 3) is the only clock near this mode.
#if LND_HDMI_TIMING == LND_HDMI_TIMING_VENDOR
// The blanking Waveshare publishes for the 10.4HP-CAPQLED (hdmi_timings=1600 0 80 32 112 720 0 30 3 33 ...
// 87000000). Their 87 MHz is unreachable, so at 80 MHz this is 80e6 / (1824 * 786) = 55.8 Hz. For a panel
// whose scaler does not lock onto the trimmed timing.
#define HDMI_HFP 80
#define HDMI_HS  32
#define HDMI_HBP 112
#define HDMI_VFP 30
#define HDMI_VS  3
#define HDMI_VBP 33
#define HDMI_NAME "1600x720@55.8Hz (vendor blanking)"
#else
// Blanking trimmed from the vendor's so that 80 MHz still lands on 60 Hz: 80e6 / (1760 * 757) = 60.05 Hz.
#define HDMI_HFP 48
#define HDMI_HS  32
#define HDMI_HBP 80
#define HDMI_VFP 21
#define HDMI_VS  3
#define HDMI_VBP 13
#define HDMI_NAME "1600x720@60Hz"
#endif
#define HDMI_PCLK_MHZ 80

static esp_err_t dsi_phy_power_on(void)
{
  // The MIPI D-PHY is powered from the P4's LDO_VO3; it goes from "no power" to "shutdown" here.
  const esp_ldo_channel_config_t ldo_cfg = {
      .chan_id = LND_DSI_PHY_LDO_CHAN,
      .voltage_mv = LND_DSI_PHY_LDO_MV,
  };
  return esp_ldo_acquire_channel(&ldo_cfg, &s_dsi_phy_ldo);
}

static esp_err_t i2c_bus_init(void)
{
  const i2c_master_bus_config_t bus_cfg = {
      .i2c_port = LND_I2C_PORT,
      .sda_io_num = LND_I2C_PIN_SDA,
      .scl_io_num = LND_I2C_PIN_SCL,
      .clk_source = I2C_CLK_SRC_DEFAULT,
      .glitch_ignore_cnt = 7,
      .flags = {.enable_internal_pullup = true},
  };
  return i2c_new_master_bus(&bus_cfg, &s_i2c_bus);
}

static esp_err_t lt8912b_io(uint16_t addr, esp_lcd_panel_io_handle_t *io)
{
  const esp_lcd_panel_io_i2c_config_t cfg = LT8912B_IO_CFG(LND_I2C_FREQ, addr);
  return esp_lcd_new_panel_io_i2c(s_i2c_bus, &cfg, io);
}

static esp_err_t hdmi_init(void)
{
  ESP_RETURN_ON_ERROR(dsi_phy_power_on(), TAG, "DSI PHY power");

  esp_lcd_dsi_bus_handle_t dsi_bus = NULL;
  const esp_lcd_dsi_bus_config_t bus_cfg = {
      .bus_id = 0,
      .num_data_lanes = LND_DSI_LANES,
      .phy_clk_src = 0,  // default
      .lane_bit_rate_mbps = LND_DSI_LANE_MBPS,
  };
  ESP_RETURN_ON_ERROR(esp_lcd_new_dsi_bus(&bus_cfg, &dsi_bus), TAG, "DSI bus");

  // The LT8912B answers on three I2C addresses: main, CEC/DSI and AVI.
  esp_lcd_panel_lt8912b_io_t io = {0};
  ESP_RETURN_ON_ERROR(lt8912b_io(LT8912B_IO_I2C_MAIN_ADDRESS, &io.main), TAG, "LT8912B main io");
  ESP_RETURN_ON_ERROR(lt8912b_io(LT8912B_IO_I2C_CEC_ADDRESS, &io.cec_dsi), TAG, "LT8912B cec io");
  ESP_RETURN_ON_ERROR(lt8912b_io(LT8912B_IO_I2C_AVI_ADDRESS, &io.avi), TAG, "LT8912B avi io");

  // RGB888 frame buffer: the LT8912B only takes RGB888 on the wire, and the DSI bridge can only
  // widen an RGB565 buffer on ESP32-P4 rev 3.0+ (earlier silicon shows a solid blue panel).
  const esp_lcd_dpi_panel_config_t dpi_cfg = {
      .dpi_clk_src = MIPI_DSI_DPI_CLK_SRC_DEFAULT,
      .dpi_clock_freq_mhz = HDMI_PCLK_MHZ,
      .virtual_channel = 0,
      .in_color_format = LCD_COLOR_FMT_RGB888,
      .out_color_format = LCD_COLOR_FMT_RGB888,
      .num_fbs = LND_LCD_NUM_FBS,
      .video_timing = {
          .h_size = LND_LCD_WIDTH,
          .v_size = LND_LCD_HEIGHT,
          .hsync_back_porch = HDMI_HBP,
          .hsync_pulse_width = HDMI_HS,
          .hsync_front_porch = HDMI_HFP,
          .vsync_back_porch = HDMI_VBP,
          .vsync_pulse_width = HDMI_VS,
          .vsync_front_porch = HDMI_VFP,
      },
      .flags = {
          .disable_lp = true,
      },
  };
  lt8912b_vendor_config_t vendor_cfg = {
      .video_timing = {
          .hfp = HDMI_HFP,
          .hs = HDMI_HS,
          .hbp = HDMI_HBP,
          .hact = LND_LCD_WIDTH,
          .htotal = LND_LCD_WIDTH + HDMI_HFP + HDMI_HS + HDMI_HBP,
          .vfp = HDMI_VFP,
          .vs = HDMI_VS,
          .vbp = HDMI_VBP,
          .vact = LND_LCD_HEIGHT,
          .vtotal = LND_LCD_HEIGHT + HDMI_VFP + HDMI_VS + HDMI_VBP,
          .h_polarity = 1,
          .v_polarity = 0,
          .vic = 0,
          .aspect_ratio = LT8912B_ASPECT_RATION_16_9,
          .pclk_mhz = HDMI_PCLK_MHZ,
      },
      .mipi_config = {
          .dsi_bus = dsi_bus,
          .dpi_config = &dpi_cfg,
          .lane_num = LND_DSI_LANES,
      },
  };
  const esp_lcd_panel_dev_config_t panel_cfg = {
      .bits_per_pixel = 24,
      .rgb_ele_order = LCD_RGB_ELEMENT_ORDER_RGB,
      .reset_gpio_num = GPIO_NUM_NC,
      .vendor_config = &vendor_cfg,
  };
  ESP_RETURN_ON_ERROR(esp_lcd_new_panel_lt8912b(&io, &panel_cfg, &s_panel), TAG, "LT8912B panel");
  ESP_RETURN_ON_ERROR(esp_lcd_panel_reset(s_panel), TAG, "panel reset");
  ESP_RETURN_ON_ERROR(esp_lcd_panel_init(s_panel), TAG, "panel init");
  ESP_LOGI(TAG, "HDMI %s, DSI %d lanes at %d Mbit/s", HDMI_NAME, LND_DSI_LANES, LND_DSI_LANE_MBPS);
  return ESP_OK;
}

void lnd_board_init(void)
{
  lnd_board_btn_set_pin(LND_BTN_BOOT_PIN);
  lnd_board_lamp_inputs_init();
  ESP_ERROR_CHECK(i2c_bus_init());
  // Without a display nothing else is useful, so a failure here stops the start (the reason is logged).
  ESP_ERROR_CHECK(hdmi_init());
  // The touch panel (USB HID behind the hub): its own task, the panel can come and go.
  lnd_usb_touch_start();
}

// ---------------------------------------------------------------------------
// Backlight: the HDMI monitor has its own, LND_HAS_BRIGHTNESS is 0. Kept so the shared code links.
// ---------------------------------------------------------------------------
void lnd_board_backlight_set(int duty)
{
  if (duty < LND_BACKLIGHT_MIN)
  {
    duty = LND_BACKLIGHT_MIN;
  }
  else if (duty > LND_BACKLIGHT_MAX)
  {
    duty = LND_BACKLIGHT_MAX;
  }
  s_backlight = duty;
}

int lnd_board_backlight_get(void)
{
  return s_backlight;
}

// ---------------------------------------------------------------------------
// microSD on the SDMMC host, 4-bit (slot 0, IO MUX pins). Set up as in Olimex's board demo: the card
// is powered through a switch on LND_SD_PIN_PWR (active low), its IO domain from the P4's on-chip LDO.
// ---------------------------------------------------------------------------
#define SD_INIT_DELAY_MS 100
#define SD_RETRIES       3

static sdmmc_card_t *s_sd_card = NULL;
static sd_pwr_ctrl_handle_t s_sd_ldo = NULL;
static char s_sd_path[16];

static void sd_power(bool on)
{
  const gpio_config_t io = {
      .pin_bit_mask = 1ULL << LND_SD_PIN_PWR,
      .mode = GPIO_MODE_OUTPUT,
  };
  gpio_config(&io);
  gpio_set_level(LND_SD_PIN_PWR, on ? 0 : 1);
}

static void sd_ldo_release(void)
{
  if (s_sd_ldo != NULL)
  {
    sd_pwr_ctrl_del_on_chip_ldo(s_sd_ldo);
    s_sd_ldo = NULL;
  }
}

static esp_err_t sd_mount_once(const char *mount_path)
{
  sdmmc_host_t host = SDMMC_HOST_DEFAULT();
  host.slot = SDMMC_HOST_SLOT_0;
  host.max_freq_khz = LND_SD_FREQ_KHZ;
  if (s_sd_ldo == NULL)
  {
    const sd_pwr_ctrl_ldo_config_t ldo_cfg = {.ldo_chan_id = LND_SD_LDO_CHAN};
    // The LDO is created at 0 mV before SDMMC picks the IO voltage; that warning is expected.
    esp_log_level_set("ldo", ESP_LOG_ERROR);
    const esp_err_t err = sd_pwr_ctrl_new_on_chip_ldo(&ldo_cfg, &s_sd_ldo);
    esp_log_level_set("ldo", ESP_LOG_INFO);
    ESP_RETURN_ON_ERROR(err, TAG, "SD LDO");
  }
  host.pwr_ctrl_handle = s_sd_ldo;

  sdmmc_slot_config_t slot = SDMMC_SLOT_CONFIG_DEFAULT();
  slot.width = 4;
  slot.flags |= SDMMC_SLOT_FLAG_INTERNAL_PULLUP;
  const esp_vfs_fat_mount_config_t mount = {
      .format_if_mount_failed = false,  // somebody else's card is not formatted
      .max_files = 3,
      .allocation_unit_size = 16 * 1024,
  };
  return esp_vfs_fat_sdmmc_mount(mount_path, &host, &slot, &mount, &s_sd_card);
}

esp_err_t lnd_board_sd_mount(const char *mount_path)
{
  if (s_sd_card != NULL)
  {
    return ESP_OK;
  }
  if (strlen(mount_path) >= sizeof(s_sd_path))
  {
    return ESP_ERR_INVALID_ARG;
  }
  esp_err_t err = ESP_FAIL;
  for (int attempt = 0; attempt <= SD_RETRIES; attempt++)
  {
    if (attempt > 0)
    {
      // Power-cycle the card before another try.
      sd_power(false);
      vTaskDelay(pdMS_TO_TICKS(150));
    }
    sd_power(true);
    vTaskDelay(pdMS_TO_TICKS(SD_INIT_DELAY_MS));
    err = sd_mount_once(mount_path);
    if (err == ESP_OK)
    {
      strlcpy(s_sd_path, mount_path, sizeof(s_sd_path));
      ESP_LOGI(TAG, "SD mounted: %s, %llu MB", s_sd_card->cid.name,
               (unsigned long long)s_sd_card->csd.capacity * s_sd_card->csd.sector_size / (1024 * 1024));
      return ESP_OK;
    }
    s_sd_card = NULL;
  }
  sd_ldo_release();
  sd_power(false);
  return err;
}

void lnd_board_sd_unmount(void)
{
  if (s_sd_card == NULL)
  {
    return;
  }
  esp_vfs_fat_sdcard_unmount(s_sd_path, s_sd_card);
  s_sd_card = NULL;
  sd_ldo_release();
  sd_power(false);
  ESP_LOGI(TAG, "SD unmounted");
}

bool lnd_board_sd_present(void)
{
  return s_sd_card != NULL && sdmmc_get_status(s_sd_card) == ESP_OK;
}

esp_err_t lnd_board_sd_space(uint64_t *total_kb, uint64_t *free_kb)
{
  if (s_sd_card == NULL)
  {
    return ESP_ERR_INVALID_STATE;
  }
  uint64_t total = 0, free_b = 0;
  ESP_RETURN_ON_ERROR(esp_vfs_fat_info(s_sd_path, &total, &free_b), TAG, "fat info");
  *total_kb = total / 1024;
  *free_kb = free_b / 1024;
  return ESP_OK;
}

// ---------------------------------------------------------------------------
// Pins the button may not take.
// ---------------------------------------------------------------------------
bool lnd_board_pin_reserved(int gpio)
{
  if (gpio == LND_BTN_BOOT_PIN)
  {
    return false;  // the default, allowed
  }
  if (gpio < 0 || gpio > 54)
  {
    return true;  // there is no such GPIO
  }
  if (lnd_board_lamp_input_pin(gpio))
  {
    return true;  // a lamp input
  }
  if (gpio == 24 || gpio == 25)
  {
    return true;  // USB-Serial-JTAG (the console)
  }
  if (gpio == 36 || gpio == 37 || gpio == 38)
  {
    return true;  // strapping pins; 37/38 are also UART0, the other console
  }
  static const int used[] = {
      LND_CAN_RX_PIN, LND_CAN_TX_PIN, LND_I2C_PIN_SDA, LND_I2C_PIN_SCL, LND_SD_PIN_PWR,
      39, 40, 41, 42, 43, 44,  // SDMMC slot 0: D0-D3, CLK, CMD
      LND_USB_HUB_RST_PIN,
      // Ethernet (RMII, SMI, PHY reset); 34/35 are strapping pins too, 35 the BOOT button
      LND_ETH_PIN_PHY_RST, LND_ETH_PIN_MDC, LND_ETH_PIN_MDIO, LND_ETH_PIN_REF_CLK, LND_ETH_PIN_TX_EN,
      LND_ETH_PIN_TXD0, LND_ETH_PIN_TXD1, LND_ETH_PIN_CRS_DV, LND_ETH_PIN_RXD0, LND_ETH_PIN_RXD1,
  };
  for (size_t i = 0; i < sizeof(used) / sizeof(used[0]); i++)
  {
    if (used[i] == gpio)
    {
      return true;
    }
  }
  return false;
}
