// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdbool.h>

// Only sample once, before GP3 becomes an output (left sensor or right arm).
bool dial_hand_valid(void);
bool dial_sensor_ready(void);
