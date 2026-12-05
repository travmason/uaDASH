# The ESP32-P4 has no Wi-Fi: there the access point and the web server are replaced by a stand-in
# (webcfg_none.c) until the web interface runs over Ethernet.
if(IDF_TARGET STREQUAL "esp32p4")
    idf_component_register(SRCS "webcfg_none.c"
                        INCLUDE_DIRS "."
                        REQUIRES freertos)
else()
    idf_component_register(SRCS "webcfg_task.c"
                        INCLUDE_DIRS "."
                        REQUIRES freertos esp_wifi esp_netif esp_event esp_http_server config can board media signals logger
                        PRIV_REQUIRES app_update esp_partition spiffs esp_timer esp_system espressif__cjson)
endif()
