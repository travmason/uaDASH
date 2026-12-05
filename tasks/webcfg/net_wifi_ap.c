// The network under the web server on the boards with Wi-Fi (ESP32-S3): an access point, brought up
// when the button is held. Moved here unchanged from webcfg_task.c when Ethernet was added (net_eth.c).

#include "webcfg_net.h"

#include "conf.h"
#include "settings.h"

#include <esp_event.h>
#include <esp_log.h>
#include <esp_mac.h>
#include <esp_netif.h>
#include <esp_wifi.h>
#include <stdio.h>
#include <string.h>

static const char *TAG = "webcfg";

// What the screen shows once the HTTP server is up too (the first lnd_net_tick).
static lnd_ap_info_t s_up;
static bool s_up_pending;

// The default name: the prefix and the end of the MAC - every dash has its own.
void lnd_net_default_ssid(char *out, size_t n)
{
  uint8_t mac[6];
  esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP);
  snprintf(out, n, LND_WIFI_AP_SSID_PREFIX "%02X%02X", mac[4], mac[5]);
}

// Who connected and who left - for the client count on the icon.
static void ap_event_handler(void *arg, esp_event_base_t base, int32_t id, void *data)
{
  if (id == WIFI_EVENT_AP_STACONNECTED)
  {
    lnd_webcfg_info_clients(+1);
  }
  else if (id == WIFI_EVENT_AP_STADISCONNECTED)
  {
    lnd_webcfg_info_clients(-1);
  }
}

bool lnd_net_start(void)
{
  lnd_wifi_settings_t w;
  lnd_settings_get_wifi(&w);

  ESP_ERROR_CHECK(esp_netif_init());
  ESP_ERROR_CHECK(esp_event_loop_create_default());
  esp_netif_create_default_wifi_ap();
  wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
  ESP_ERROR_CHECK(esp_wifi_init(&init));

  wifi_config_t wc = {0};
  if (w.ssid[0])
  {
    strlcpy((char *)wc.ap.ssid, w.ssid, sizeof(wc.ap.ssid));
  }
  else
  {
    lnd_net_default_ssid((char *)wc.ap.ssid, sizeof(wc.ap.ssid));
  }
  wc.ap.ssid_len = strlen((char *)wc.ap.ssid);
  wc.ap.channel = 1;
  wc.ap.max_connection = 4;
  if (strlen(w.password) >= LND_WIFI_AP_PASSWORD_MIN_LEN)
  {
    strlcpy((char *)wc.ap.password, w.password, sizeof(wc.ap.password));
    wc.ap.authmode = WIFI_AUTH_WPA2_PSK;
  }
  else
  {
    ESP_LOGW(TAG, "AP password shorter than %d - open network", LND_WIFI_AP_PASSWORD_MIN_LEN);
    wc.ap.authmode = WIFI_AUTH_OPEN;
  }

  ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_AP_STACONNECTED, ap_event_handler, NULL));
  ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_AP_STADISCONNECTED, ap_event_handler, NULL));
  ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
  ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &wc));
  ESP_ERROR_CHECK(esp_wifi_start());
  ESP_LOGW(TAG, "Access point \"%s\" up, open http://192.168.4.1/", wc.ap.ssid);

  s_up = (lnd_ap_info_t){.state = LND_AP_UP, .wired = false};
  strlcpy(s_up.ssid, (const char *)wc.ap.ssid, sizeof(s_up.ssid));
  strlcpy(s_up.password, wc.ap.authmode == WIFI_AUTH_OPEN ? "" : (const char *)wc.ap.password, sizeof(s_up.password));
  strlcpy(s_up.addr, "192.168.4.1", sizeof(s_up.addr));
  s_up_pending = true;
  return true;
}

void lnd_net_tick(void)
{
  // Only now are the network and the site ready - the screen shows the connection data.
  if (s_up_pending)
  {
    s_up_pending = false;
    lnd_webcfg_info_set(&s_up);
  }
}
