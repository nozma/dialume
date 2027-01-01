// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdbool.h>
void dial_probe_init(void);
void dial_probe_task(void);
void dial_probe_suspend(void);
void dial_probe_resume(void);
bool dial_probe_permit(void);
