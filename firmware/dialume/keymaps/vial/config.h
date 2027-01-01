#pragma once
#define VIAL_KEYBOARD_UID {0x4d,0x6f,0x31,0x38,0x44,0x4c,0x4d,0x45}
#define VIAL_UNLOCK_COMBO_ROWS {0, 4}
#define VIAL_UNLOCK_COMBO_COLS {0, 5}

// This Vial-QMK revision uses a random 24-bit BUILD_ID as its EEPROM marker.
// Import the generated header first, then give compatible Dialume builds one
// storage format ID. Bump on incompatible QMK, matrix or EEPROM layout changes.
#if defined(VIAL_ENABLE) && !defined(__ASSEMBLER__)
#    include "version.h"
#    ifndef BUILD_ID
#        error "Review Vial EEPROM compatibility before updating QMK"
#    endif
#    undef BUILD_ID
#    define BUILD_ID 0x444C01u
#endif
