# The HTTP server and its pages are the same on every board; the network under them depends on the
# chip: the Wi-Fi access point on the ESP32-S3 (net_wifi_ap.c), Ethernet on the ESP32-P4, which has
# no Wi-Fi (net_eth.c). See webcfg_net.h.
if(IDF_TARGET STREQUAL "esp32p4")
    set(net_src "net_eth.c")
    set(net_req esp_eth)
else()
    set(net_src "net_wifi_ap.c")
    set(net_req esp_wifi)
endif()

idf_component_register(SRCS "webcfg_task.c" "${net_src}"
                    INCLUDE_DIRS "."
                    REQUIRES freertos esp_netif esp_event esp_http_server config can board media signals logger
                    PRIV_REQUIRES ${net_req} app_update esp_partition spiffs esp_timer esp_system espressif__cjson)
