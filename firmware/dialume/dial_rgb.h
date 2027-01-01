// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdbool.h>
void dial_rgb_start(void);
void dial_rgb_pause(void);
void dial_rgb_resume(void);
void dial_rgb_task(void);
bool dial_rgb_stable(void);
bool dial_display_requested(void);
bool dial_display_ready(void);
