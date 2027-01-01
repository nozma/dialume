POINTING_DEVICE_ENABLE = yes
POINTING_DEVICE_DRIVER = custom
SRC += pmw3610.c
ENCODER_ENABLE = yes
UART_DRIVER_REQUIRED = yes
SRC += hand.c guard.c

# Diagnostic build only. Keep the normal transaction table unchanged.
ifeq ($(DIALUME_LINK_PROBE),yes)
    OPT_DEFS += -DDIALUME_LINK_PROBE
    SRC += link_probe.c
endif
