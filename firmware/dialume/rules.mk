POINTING_DEVICE_ENABLE = yes
POINTING_DEVICE_DRIVER = custom
SRC += pmw3610.c
ENCODER_ENABLE = yes
UART_DRIVER_REQUIRED = yes
SRC += hand.c guard.c boot_chord.c link_probe.c

# Only the two split test modes send status. All builds reserve the same RPC.
ifeq ($(DIALUME_RIGHT_BENCH),yes)
    OPT_DEFS += -DDIALUME_RIGHT_BENCH
endif
ifeq ($(DIALUME_LINK_PROBE),yes)
    OPT_DEFS += -DDIALUME_LINK_PROBE
endif
ifeq ($(DIALUME_SPLIT_BENCH),yes)
    OPT_DEFS += -DDIALUME_SPLIT_BENCH
endif

CUSTOM_MATRIX = lite
SRC += row_decoder.c

RGB_MATRIX_ENABLE = yes
RGB_MATRIX_DRIVER = custom
WS2812_DRIVER_REQUIRED = yes
WS2812_DRIVER = vendor
SRC += dial_rgb.c
