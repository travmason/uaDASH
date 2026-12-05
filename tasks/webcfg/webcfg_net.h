#pragma once

// Inside the webcfg component: the network under the HTTP server. One of the two implementations is
// built, by the chip (CMakeLists.txt):
//   net_wifi_ap.c  the Wi-Fi access point (ESP32-S3 boards)
//   net_eth.c      Ethernet (ESP32-P4 board, which has no Wi-Fi)

#include "sdkconfig.h"
#include "webcfg_task.h"

#include <stddef.h>

#if CONFIG_SOC_WIFI_SUPPORTED
#define LND_WEBCFG_WIFI 1
#else
#define LND_WEBCFG_WIFI 0
#endif

// Ethernet is up from power-on; the access point only when asked for (the button).
#define LND_WEBCFG_ALWAYS_ON (!LND_WEBCFG_WIFI)

// Brings the network up. Called once, from the webcfg task, before the HTTP server starts.
// Returns false when the network could not be started (the reason is logged).
bool lnd_net_start(void);

// Called every LND_WEBCFG_TICK_MS from the webcfg task once the network was started.
void lnd_net_tick(void);

#if LND_WEBCFG_WIFI
// The access point's default name: the prefix and the end of the MAC.
void lnd_net_default_ssid(char *out, size_t n);
#endif

// The state shown on the screen and by /api/status, kept by webcfg_task.c.
void lnd_webcfg_info_set(const lnd_ap_info_t *info);  // all of it except the client count
void lnd_webcfg_info_clients(int delta);
