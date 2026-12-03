// Touch on the ESP32-P4 board: the HDMI panel's touch is a USB HID digitizer on one of the board's USB-A
// sockets, behind its FE1.1s hub. Read here as single points for the gesture code (tasks/touch).
//
// Why this did not work in the p4_production_test project, and what is different here
// ------------------------------------------------------------------------------------
// The FE1.1s is a High-Speed hub; the touch controller is a Full-Speed device. A Full-Speed device behind
// a High-Speed hub needs split transactions through the hub's transaction translator (TT), which the
// ESP-IDF USB host stack does not implement (still true in espressif/usb 1.6.1), so it refused the device:
//     HUB: Connected device is FS, transaction translator (TT) is not supported
// Claiming the P4's other, Full-Speed-only controller instead took the USB-Serial-JTAG console with it.
//
// The fix: run the High-Speed controller as a Full/Low-Speed-only host (it keeps its own UTMI PHY; the
// console is not touched). It then never answers the hub's High-Speed chirp, the hub connects at Full
// Speed, and a Full-Speed device behind a Full-Speed hub needs no TT. espressif/usb 1.6 has this as
// usb_host_config_t.fsls_only, but it needs USB DWC HAL support that reached ESP-IDF's release branches
// after the v6.1.1 tag. Until the ESP-IDF in use has it (USB_DWC_HAL_INIT_HAS_CONFIG), the same thing is
// done here from outside: HCFG.FSLSSupp is set on the High-Speed core while its port is not enabled, and
// set again after a recovery (a core soft reset clears it). Only USB 1.1 speeds are available on the
// sockets then, which is all a touch panel needs.
//
// Also kept from the original:
//  - the input report layout is decoded from the device's report descriptor, not assumed;
//  - only the first contact is taken, and a complete touch report is kept over a later mouse-emulation one.
// Added:
//  - input and feature fields keep separate bit offsets (they are counted separately per report ID);
//  - a "Device Mode" / "Input Mode" feature (Digitizers 0x52), which many multi-touch panels have, is set
//    to 2 (multi-input): some panels only send mouse-emulation reports until the host does that.

#include "usb_touch_p4.h"

#include "board.h"

#include <driver/gpio.h>
#include <esp_log.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <hal/usb_dwc_hal.h>
#include <hal/usb_dwc_ll.h>
#include <string.h>
#include <usb/hid_host.h>
#include <usb/usb_host.h>

static const char *TAG = "usb_touch";

#if defined(USB_DWC_HAL_INIT_HAS_CONFIG)
#define FSLS_BY_HOST_LIB 1   // usb_host_config_t.fsls_only does it
#else
#define FSLS_BY_HOST_LIB 0   // done here (fsls_hold)
#endif

#define USB_TASK_STACK  4096
#define USB_TASK_PRIO   6
#define HID_TASK_STACK  4096
#define HID_TASK_PRIO   5
#define FSLS_POLL_MS    5    // how often the FS/LS-only bit is looked at while waiting for events

// HID usages (HID Usage Tables)
#define UP_GENERIC_DESKTOP 0x01
#define UP_DIGITIZER       0x0D
#define USAGE_X            0x30
#define USAGE_Y            0x31
#define USAGE_TIP_SWITCH   0x42
#define USAGE_DEVICE_MODE  0x52  // a.k.a. Input Mode, in the Device Configuration collection
#define DEVICE_MODE_MULTI  2     // 0 mouse, 1 single input, 2 multi-input

// Where the fields sit in the reports, decoded from the report descriptor.
typedef struct {
  bool valid;
  uint8_t report_id;  // 0 when the device does not use report IDs
  uint16_t x_bit, x_size;
  uint16_t y_bit, y_size;
  uint16_t tip_bit;   // UINT16_MAX when there is no tip switch
  int32_t x_max, y_max;
  // the Device Mode feature, if there is one
  bool mode_found;
  uint8_t mode_report_id;
  uint16_t mode_bit, mode_size, mode_report_bits;
} touch_layout_t;

static struct {
  touch_layout_t layout;
  portMUX_TYPE lock;
  int32_t x, y;        // last point, screen px
  bool pressed;
  bool connected;
  bool started;
} s = {.lock = portMUX_INITIALIZER_UNLOCKED};

// ---------------------------------------------------------------------------
// Report descriptor
// ---------------------------------------------------------------------------
static uint32_t item_value(const uint8_t *p, int size)
{
  switch (size)
  {
  case 1:
    return p[0];
  case 2:
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
  case 4:
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
  default:
    return 0;
  }
}

// Walks the descriptor, keeping the running bit offsets of the input and feature fields of the current
// report, and records where X, Y and the tip switch of the first contact land, and the Device Mode feature.
static bool parse_report_descriptor(const uint8_t *d, size_t len, touch_layout_t *out)
{
  memset(out, 0, sizeof(*out));
  out->tip_bit = UINT16_MAX;

  uint16_t usage_page = 0;
  uint32_t usages[16];
  int usage_cnt = 0;
  uint32_t logical_max = 0, report_size = 0, report_count = 0;
  uint8_t report_id = 0;
  uint32_t in_off = 0, feat_off = 0;  // bit offsets inside the current report, per report type
  bool in_digitizer = false, got_x = false, got_y = false;

  size_t i = 0;
  while (i < len)
  {
    const uint8_t item = d[i++];
    const int size = (item & 0x03) == 3 ? 4 : (item & 0x03);
    if (i + (size_t)size > len)
    {
      break;
    }
    const uint32_t val = item_value(&d[i], size);
    const uint8_t tag = item & 0xFC;
    i += size;

    switch (tag)
    {
    case 0x04:  // Usage Page
      usage_page = (uint16_t)val;
      in_digitizer |= usage_page == UP_DIGITIZER;
      break;
    case 0x08:  // Usage
      if (usage_cnt < (int)(sizeof(usages) / sizeof(usages[0])))
      {
        // a 4-byte usage carries its own page in the top half
        usages[usage_cnt++] = size == 4 ? val : ((uint32_t)usage_page << 16) | (val & 0xFFFF);
      }
      break;
    case 0x24:  // Logical Maximum
      logical_max = val;
      break;
    case 0x74:  // Report Size
      report_size = val;
      break;
    case 0x94:  // Report Count
      report_count = val;
      break;
    case 0x84:  // Report ID: the offsets start again
      if (report_id != (uint8_t)val)
      {
        if (out->mode_found && out->mode_report_id == report_id && out->mode_report_bits == 0)
        {
          out->mode_report_bits = (uint16_t)feat_off;  // the Device Mode report has ended
        }
        report_id = (uint8_t)val;
        in_off = feat_off = 0;
        // A report with only some of the fields is abandoned; a complete contact is kept: panels often
        // follow the touch report with a mouse-emulation one, whose X/Y must not replace it.
        if (!out->valid)
        {
          got_x = got_y = false;
          out->tip_bit = UINT16_MAX;
        }
      }
      break;
    case 0x80:  // Input
      for (uint32_t f = 0; f < report_count; f++)
      {
        const uint32_t u = f < (uint32_t)usage_cnt ? usages[f] : (usage_cnt ? usages[usage_cnt - 1] : 0);
        const uint16_t up = (uint16_t)(u >> 16), id = (uint16_t)(u & 0xFFFF);
        const uint32_t at = in_off + f * report_size;
        const bool xy_open = in_digitizer && !out->valid && up == UP_GENERIC_DESKTOP;
        if (xy_open && id == USAGE_X && !got_x)
        {
          out->x_bit = (uint16_t)at;
          out->x_size = (uint16_t)report_size;
          out->x_max = (int32_t)logical_max;
          out->report_id = report_id;
          got_x = true;
        }
        else if (xy_open && id == USAGE_Y && !got_y)
        {
          out->y_bit = (uint16_t)at;
          out->y_size = (uint16_t)report_size;
          out->y_max = (int32_t)logical_max;
          got_y = true;
        }
        else if (up == UP_DIGITIZER && id == USAGE_TIP_SWITCH && out->tip_bit == UINT16_MAX &&
                 (!out->valid || report_id == out->report_id))
        {
          out->tip_bit = (uint16_t)at;  // only a tip switch of the same report as the contact
        }
      }
      in_off += report_size * report_count;
      usage_cnt = 0;
      break;
    case 0xB0:  // Feature
      for (uint32_t f = 0; f < report_count && !out->mode_found; f++)
      {
        const uint32_t u = f < (uint32_t)usage_cnt ? usages[f] : (usage_cnt ? usages[usage_cnt - 1] : 0);
        if ((u >> 16) == UP_DIGITIZER && (u & 0xFFFF) == USAGE_DEVICE_MODE)
        {
          out->mode_found = true;
          out->mode_report_id = report_id;
          out->mode_bit = (uint16_t)(feat_off + f * report_size);
          out->mode_size = (uint16_t)report_size;
        }
      }
      feat_off += report_size * report_count;
      usage_cnt = 0;
      break;
    case 0x90:  // Output: counted separately again, nothing needed from it
    case 0xA0:  // Collection
    case 0xC0:  // End Collection
      usage_cnt = 0;
      break;
    default:
      break;
    }
    if (got_x && got_y)
    {
      out->valid = true;
    }
  }
  if (out->mode_found && out->mode_report_bits == 0)
  {
    out->mode_report_bits = (uint16_t)feat_off;  // it was the last report
  }
  return out->valid && out->x_max > 0 && out->y_max > 0;
}

static uint32_t extract_bits(const uint8_t *data, size_t len, uint32_t bit, uint32_t nbits)
{
  uint32_t v = 0;
  for (uint32_t n = 0; n < nbits && n < 32; n++)
  {
    const uint32_t b = bit + n;
    if (b / 8 >= len)
    {
      break;
    }
    if (data[b / 8] & (1u << (b % 8)))
    {
      v |= 1u << n;
    }
  }
  return v;
}

// ---------------------------------------------------------------------------
// HID
// ---------------------------------------------------------------------------
static void decode_report(const uint8_t *data, size_t len)
{
  const touch_layout_t *l = &s.layout;
  if (!l->valid)
  {
    return;
  }
  // With report IDs byte 0 is the ID and the descriptor's offsets count from the byte after it.
  if (l->report_id != 0)
  {
    if (len < 1 || data[0] != l->report_id)
    {
      return;  // another report: contact count, mouse emulation, ...
    }
    data++;
    len--;
  }
  const uint32_t rx = extract_bits(data, len, l->x_bit, l->x_size);
  const uint32_t ry = extract_bits(data, len, l->y_bit, l->y_size);
  const bool tip = l->tip_bit == UINT16_MAX ? true : extract_bits(data, len, l->tip_bit, 1) != 0;

  int32_t x = (int32_t)((uint64_t)rx * LND_LCD_WIDTH / (uint32_t)l->x_max);
  int32_t y = (int32_t)((uint64_t)ry * LND_LCD_HEIGHT / (uint32_t)l->y_max);
  x = x < 0 ? 0 : (x >= (int32_t)LND_LCD_WIDTH ? (int32_t)LND_LCD_WIDTH - 1 : x);
  y = y < 0 ? 0 : (y >= (int32_t)LND_LCD_HEIGHT ? (int32_t)LND_LCD_HEIGHT - 1 : y);

  portENTER_CRITICAL(&s.lock);
  s.x = x;
  s.y = y;
  s.pressed = tip;
  portEXIT_CRITICAL(&s.lock);
}

static void iface_event_cb(hid_host_device_handle_t dev, const hid_host_interface_event_t event, void *arg)
{
  (void)arg;
  uint8_t data[64];
  size_t len = 0;
  switch (event)
  {
  case HID_HOST_INTERFACE_EVENT_INPUT_REPORT:
    if (hid_host_device_get_raw_input_report_data(dev, data, sizeof(data), &len) == ESP_OK)
    {
      decode_report(data, len);
    }
    break;
  case HID_HOST_INTERFACE_EVENT_DISCONNECTED:
    ESP_LOGW(TAG, "touch panel disconnected");
    portENTER_CRITICAL(&s.lock);
    s.connected = false;
    s.pressed = false;
    s.layout.valid = false;
    portEXIT_CRITICAL(&s.lock);
    hid_host_device_close(dev);
    break;
  case HID_HOST_INTERFACE_EVENT_TRANSFER_ERROR:
    ESP_LOGW(TAG, "transfer error");
    break;
  default:
    break;
  }
}

// Multi-touch panels made for Windows often start in mouse emulation; Device Mode = 2 switches them over.
static void set_device_mode(hid_host_device_handle_t dev, const touch_layout_t *l)
{
  if (!l->mode_found || l->mode_report_bits == 0 || l->mode_report_bits > 8 * 32)
  {
    return;
  }
  uint8_t buf[33] = {0};
  size_t n = 0;
  if (l->mode_report_id != 0)
  {
    buf[n++] = l->mode_report_id;  // the ID goes first in the data of a Set_Report too
  }
  uint8_t *body = &buf[n];
  for (uint32_t b = 0; b < l->mode_size && b < 8; b++)
  {
    if (DEVICE_MODE_MULTI & (1u << b))
    {
      body[(l->mode_bit + b) / 8] |= (uint8_t)(1u << ((l->mode_bit + b) % 8));
    }
  }
  n += (l->mode_report_bits + 7) / 8;
  const esp_err_t err = hid_class_request_set_report(dev, HID_REPORT_TYPE_FEATURE, l->mode_report_id, buf, n);
  ESP_LOGI(TAG, "Device Mode -> multi-input (report %d): %s", l->mode_report_id, esp_err_to_name(err));
}

static void device_event_cb(hid_host_device_handle_t dev, const hid_host_driver_event_t event, void *arg)
{
  (void)arg;
  if (event != HID_HOST_DRIVER_EVENT_CONNECTED)
  {
    return;
  }
  hid_host_dev_params_t params;
  if (hid_host_device_get_params(dev, &params) != ESP_OK)
  {
    return;
  }
  ESP_LOGI(TAG, "HID device: addr %d, interface %d, subclass %d, protocol %d", params.addr, params.iface_num,
           params.sub_class, params.proto);
  const hid_host_device_config_t cfg = {.callback = iface_event_cb, .callback_arg = NULL};
  if (hid_host_device_open(dev, &cfg) != ESP_OK)
  {
    ESP_LOGE(TAG, "hid_host_device_open failed");
    return;
  }
  size_t desc_len = 0;
  const uint8_t *desc = hid_host_get_report_descriptor(dev, &desc_len);
  touch_layout_t layout;
  if (desc == NULL || desc_len == 0 || !parse_report_descriptor(desc, desc_len, &layout))
  {
    // Not a digitizer (a keyboard on another socket, a second interface of the panel), or a layout this
    // parser does not know: the descriptor goes to the log so it can be decoded by hand.
    ESP_LOGW(TAG, "interface %d: no digitizer X/Y in its report descriptor (%d bytes)", params.iface_num, (int)desc_len);
    if (desc != NULL)
    {
      ESP_LOG_BUFFER_HEX_LEVEL(TAG, desc, desc_len > 256 ? 256 : desc_len, ESP_LOG_INFO);
    }
    hid_host_device_close(dev);
    return;
  }
  ESP_LOGI(TAG, "digitizer: report %d, x bit %u (%u bits, max %ld), y bit %u (%u bits, max %ld), tip bit %u%s",
           layout.report_id, layout.x_bit, layout.x_size, (long)layout.x_max, layout.y_bit, layout.y_size,
           (long)layout.y_max, layout.tip_bit, layout.mode_found ? ", has Device Mode" : "");
  set_device_mode(dev, &layout);
  portENTER_CRITICAL(&s.lock);
  s.layout = layout;
  s.connected = true;
  portEXIT_CRITICAL(&s.lock);
  if (hid_host_device_start(dev) != ESP_OK)
  {
    ESP_LOGE(TAG, "hid_host_device_start failed");
  }
}

// ---------------------------------------------------------------------------
// USB host
// ---------------------------------------------------------------------------
static void hub_reset(void)
{
  const gpio_config_t io = {.pin_bit_mask = 1ULL << LND_USB_HUB_RST_PIN, .mode = GPIO_MODE_OUTPUT};
  gpio_config(&io);
  gpio_set_level(LND_USB_HUB_RST_PIN, 0);  // HUB_RST# is active low
  vTaskDelay(pdMS_TO_TICKS(30));
  gpio_set_level(LND_USB_HUB_RST_PIN, 1);
  vTaskDelay(pdMS_TO_TICKS(100));
}

#if !FSLS_BY_HOST_LIB
// HCFG.FSLSSupp on the High-Speed core (peripheral 0): what usb_host_config_t.fsls_only does on an ESP-IDF
// that supports it. Only written while the port is not enabled, i.e. before the reset that would let the
// hub chirp; a recovery (core soft reset) clears it, and it is set again before the next connection.
static void fsls_hold(void)
{
  usb_dwc_dev_t *hw = USB_DWC_LL_GET_HW(0);
  if (!hw->hcfg_reg.fslssupp && !usb_dwc_ll_hprt_get_port_en(hw))
  {
    usb_dwc_ll_hcfg_set_fsls_supp_only(hw);
  }
}
#endif

static void usb_task(void *arg)
{
  (void)arg;
  hub_reset();  // here, not in lnd_usb_touch_start(): its delays do not hold up the start

  const usb_host_config_t host_cfg = {
      .skip_phy_setup = false,
      .intr_flags = ESP_INTR_FLAG_LEVEL1,
      .peripheral_map = BIT0,  // the High-Speed controller, where the hub is; the console's PHY stays free
#if FSLS_BY_HOST_LIB
      .fsls_only = true,
#else
      .root_port_unpowered = true,  // powered below, once FSLSSupp is set
#endif
  };
  esp_err_t err = usb_host_install(&host_cfg);
  if (err != ESP_OK)
  {
    ESP_LOGE(TAG, "usb_host_install: %s", esp_err_to_name(err));
    vTaskDelete(NULL);
    return;
  }
#if !FSLS_BY_HOST_LIB
  fsls_hold();
  usb_host_lib_set_root_port_power(true);
#endif

  const hid_host_driver_config_t hid_cfg = {
      .create_background_task = true,
      .task_priority = HID_TASK_PRIO,
      .stack_size = HID_TASK_STACK,
      .core_id = 0,
      .callback = device_event_cb,
      .callback_arg = NULL,
  };
  err = hid_host_install(&hid_cfg);
  if (err != ESP_OK)
  {
    ESP_LOGE(TAG, "hid_host_install: %s", esp_err_to_name(err));
    vTaskDelete(NULL);
    return;
  }
  ESP_LOGI(TAG, "USB host up (Full/Low-Speed only%s), waiting for the touch panel",
           FSLS_BY_HOST_LIB ? "" : ", set by the board code");

  while (1)
  {
    uint32_t flags = 0;
#if FSLS_BY_HOST_LIB
    usb_host_lib_handle_events(portMAX_DELAY, &flags);
#else
    usb_host_lib_handle_events(pdMS_TO_TICKS(FSLS_POLL_MS), &flags);
    fsls_hold();
#endif
    if (flags & USB_HOST_LIB_EVENT_FLAGS_NO_CLIENTS)
    {
      usb_host_device_free_all();
    }
  }
}

void lnd_usb_touch_start(void)
{
  if (s.started)
  {
    return;
  }
  s.started = true;
  if (xTaskCreatePinnedToCore(usb_task, "usb_host", USB_TASK_STACK, NULL, USB_TASK_PRIO, NULL, 0) != pdPASS)
  {
    ESP_LOGE(TAG, "no memory for the USB task");
    s.started = false;
  }
}

bool lnd_usb_touch_read(int *x, int *y)
{
  portENTER_CRITICAL(&s.lock);
  const bool down = s.connected && s.pressed;
  *x = s.x;
  *y = s.y;
  portEXIT_CRITICAL(&s.lock);
  return down;
}

bool lnd_usb_touch_connected(void)
{
  return s.connected;
}
