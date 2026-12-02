#pragma once
#include <stdbool.h>
#include <stdint.h>

// Configuration over the network: an HTTP server on top of
//  - the Wi-Fi access point (boards with Wi-Fi, net_wifi_ap.c). While driving, Wi-Fi is off. The
//    access point is brought up by holding the button (buttons_task) and goes down only with a
//    restart. The SSID is nDash-XXXX (the tail of the MAC) or the one from the settings, WPA2;
//  - Ethernet (the ESP32-P4 board, which has no Wi-Fi; net_eth.c). Up from power-on: nothing is
//    radiated and nobody can join without a cable. The address comes from DHCP, or without a DHCP
//    server (a laptop on a direct cable) a link-local 169.254.x.x one; the screen shows it.
//
// HTTP: static files from the www partition (LND_WWW_BASE_PATH); the /ota page is
// built into the firmware (ota_page.h); modifying requests and OTA are protected by
// an optional password (common/config/auth.h).

void lnd_webcfg_task_start(void);

// Asks for the access point to come up. Does not block, safe from any task: the
// webcfg task does it within LND_WEBCFG_TICK_MS.
void lnd_webcfg_start(void);

// true if the network is up (or coming up).
bool lnd_webcfg_running(void);

// The state of the network for the screen: off / starting (the button was held and the
// network is not up yet; Ethernet: no cable or no address yet) / up.
typedef enum {
  LND_AP_OFF = 0,
  LND_AP_STARTING,
  LND_AP_UP,
} lnd_ap_state_t;

typedef struct {
  lnd_ap_state_t state;
  bool wired;          // Ethernet: there is no network name and password, only the address
  char ssid[33];       // the access point's name
  char password[65];   // empty while the network is open
  char addr[16];       // the address the pages are at, "" until there is one
  bool link_local;     // Ethernet: the address is a self-assigned 169.254.x.x one (no DHCP server)
  uint8_t clients;     // Wi-Fi: devices connected right now
} lnd_ap_info_t;

void lnd_webcfg_get_ap_info(lnd_ap_info_t *out);
