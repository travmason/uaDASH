idf_component_register(SRCS "layout.c" "settings.c" "can_map.c" "auth.c" "bench_cmds.c" "units.c"
                    INCLUDE_DIRS "."
                    REQUIRES nvs_flash freertos espressif__cjson)

# NDASH_DEMO build option (top-level CMakeLists.txt): the default of can.demo.
# NDASH_LAYOUT_WIDE (set from the board): the built-in layout for the 1600x720 panel instead of the 800x480 one.
target_compile_definitions(${COMPONENT_LIB} PRIVATE "NDASH_DEMO=${NDASH_DEMO}" "NDASH_LAYOUT_BUILTIN=${NDASH_LAYOUT_BUILTIN}"
                           "NDASH_LAYOUT_WIDE=${NDASH_LAYOUT_WIDE}")
