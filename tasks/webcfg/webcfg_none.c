// Stand-in for the web configuration on boards without Wi-Fi (the ESP32-P4 has no radio). The
// access point never comes up: holding the button does nothing more than on a board where the
// AP is already up. The web interface over Ethernet replaces this file once it exists.

#include "webcfg_task.h"

#include <esp_log.h>
#include <string.h>

static const char *TAG = "webcfg";

void lnd_webcfg_task_start(void)
{
  ESP_LOGI(TAG, "no Wi-Fi on this board: web configuration not available");
}

void lnd_webcfg_start(void)
{
  ESP_LOGW(TAG, "no Wi-Fi on this board: the access point cannot be started");
}

bool lnd_webcfg_running(void)
{
  return false;
}

void lnd_webcfg_get_ap_info(lnd_ap_info_t *out)
{
  memset(out, 0, sizeof(*out));
  out->state = LND_AP_OFF;
}
