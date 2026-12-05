// The network under the web server on the ESP32-P4 board, which has no Wi-Fi: Ethernet through the
// P4's EMAC (RMII) and the board's IP101 PHY. Up from power-on; nothing is radiated and nobody can join
// without plugging in a cable.
//
// The address comes from DHCP (a router, a laptop sharing its connection). Without a DHCP server - a
// laptop on a direct cable - lwIP gives itself a link-local 169.254.x.x address after a few seconds
// (CONFIG_LWIP_AUTOIP), as the laptop does; the screen shows whichever address the pages are at.

#include "webcfg_net.h"

#include "board.h"

#include <esp_eth.h>
#include <esp_eth_phy_ip101.h>
#include <esp_event.h>
#include <esp_log.h>
#include <esp_netif.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>

static const char *TAG = "webcfg";

#define HOSTNAME "ndash"  // what a router lists the dash as

static esp_netif_t *s_netif;
static atomic_bool s_link;

static void eth_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
  if (id == ETHERNET_EVENT_CONNECTED)
  {
    ESP_LOGI(TAG, "Ethernet link up");
    atomic_store(&s_link, true);
  }
  else if (id == ETHERNET_EVENT_DISCONNECTED)
  {
    ESP_LOGI(TAG, "Ethernet link down");
    atomic_store(&s_link, false);
  }
}

bool lnd_net_start(void)
{
  esp_err_t err = esp_netif_init();
  if (err == ESP_OK)
  {
    err = esp_event_loop_create_default();
  }
  if (err != ESP_OK && err != ESP_ERR_INVALID_STATE)
  {
    ESP_LOGE(TAG, "network stack: %s", esp_err_to_name(err));
    return false;
  }

  const esp_netif_config_t netif_cfg = ESP_NETIF_DEFAULT_ETH();
  s_netif = esp_netif_new(&netif_cfg);
  if (s_netif == NULL)
  {
    ESP_LOGE(TAG, "esp_netif_new failed");
    return false;
  }
  esp_netif_set_hostname(s_netif, HOSTNAME);

  eth_esp32_emac_config_t emac_cfg = ETH_ESP32_EMAC_DEFAULT_CONFIG();
  emac_cfg.interface = EMAC_DATA_INTERFACE_RMII;
  emac_cfg.smi_gpio.mdc_num = LND_ETH_PIN_MDC;
  emac_cfg.smi_gpio.mdio_num = LND_ETH_PIN_MDIO;
  // The PHY makes the 50 MHz RMII reference clock; the P4 takes it in.
  emac_cfg.clock_config.rmii.clock_mode = EMAC_CLK_EXT_IN;
  emac_cfg.clock_config.rmii.clock_gpio = LND_ETH_PIN_REF_CLK;
  emac_cfg.emac_dataif_gpio.rmii.tx_en_num = LND_ETH_PIN_TX_EN;
  emac_cfg.emac_dataif_gpio.rmii.txd0_num = LND_ETH_PIN_TXD0;
  emac_cfg.emac_dataif_gpio.rmii.txd1_num = LND_ETH_PIN_TXD1;
  emac_cfg.emac_dataif_gpio.rmii.crs_dv_num = LND_ETH_PIN_CRS_DV;
  emac_cfg.emac_dataif_gpio.rmii.rxd0_num = LND_ETH_PIN_RXD0;
  emac_cfg.emac_dataif_gpio.rmii.rxd1_num = LND_ETH_PIN_RXD1;
  const eth_mac_config_t mac_cfg = ETH_MAC_DEFAULT_CONFIG();
  esp_eth_mac_t *mac = esp_eth_mac_new_esp32(&emac_cfg, &mac_cfg);

  eth_phy_config_t phy_cfg = ETH_PHY_DEFAULT_CONFIG();
  phy_cfg.phy_addr = LND_ETH_PHY_ADDR;
  phy_cfg.reset_gpio_num = LND_ETH_PIN_PHY_RST;
  esp_eth_phy_t *phy = esp_eth_phy_new_ip101(&phy_cfg);
  if (mac == NULL || phy == NULL)
  {
    ESP_LOGE(TAG, "Ethernet MAC/PHY could not be created");
    return false;
  }

  esp_eth_handle_t eth = NULL;
  const esp_eth_config_t eth_cfg = ETH_DEFAULT_CONFIG(mac, phy);
  err = esp_eth_driver_install(&eth_cfg, &eth);
  if (err != ESP_OK)
  {
    // Typically the PHY does not answer on MDIO: wrong address or pins, or no power to it.
    ESP_LOGE(TAG, "Ethernet driver: %s", esp_err_to_name(err));
    return false;
  }
  err = esp_netif_attach(s_netif, esp_eth_new_netif_glue(eth));
  if (err == ESP_OK)
  {
    err = esp_event_handler_register(ETH_EVENT, ESP_EVENT_ANY_ID, eth_event, NULL);
  }
  if (err == ESP_OK)
  {
    err = esp_eth_start(eth);
  }
  if (err != ESP_OK)
  {
    ESP_LOGE(TAG, "Ethernet start: %s", esp_err_to_name(err));
    return false;
  }
  ESP_LOGI(TAG, "Ethernet started, waiting for a cable");

  const lnd_ap_info_t info = {.state = LND_AP_STARTING, .wired = true};
  lnd_webcfg_info_set(&info);
  return true;
}

// The address can come and go (cable, DHCP lease, link-local fallback): it is looked at every tick
// rather than followed through the IP events, which do not cover the link-local one.
void lnd_net_tick(void)
{
  static char shown[16];
  static bool shown_up;

  esp_netif_ip_info_t ip = {0};
  const bool up = atomic_load(&s_link) && esp_netif_get_ip_info(s_netif, &ip) == ESP_OK && ip.ip.addr != 0;
  char addr[16] = "";
  if (up)
  {
    snprintf(addr, sizeof(addr), IPSTR, IP2STR(&ip.ip));
  }
  if (up == shown_up && strcmp(addr, shown) == 0)
  {
    return;
  }
  shown_up = up;
  strlcpy(shown, addr, sizeof(shown));

  lnd_ap_info_t info = {.state = up ? LND_AP_UP : LND_AP_STARTING, .wired = true};
  if (up)
  {
    strlcpy(info.addr, addr, sizeof(info.addr));
    info.link_local = esp_ip4_addr1(&ip.ip) == 169 && esp_ip4_addr2(&ip.ip) == 254;
    ESP_LOGW(TAG, "Web interface at http://%s/%s", addr, info.link_local ? " (link-local, no DHCP server)" : "");
  }
  lnd_webcfg_info_set(&info);
}
