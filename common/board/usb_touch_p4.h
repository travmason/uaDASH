#pragma once

// The ESP32-P4 board's touch: a USB HID digitizer behind the board's USB hub (usb_touch_p4.c).

#include <stdbool.h>

// Starts the USB host and the HID driver in a task of their own; the panel can be plugged in any time.
void lnd_usb_touch_start(void);

// true while a finger is down; (x, y) is the last point, screen px.
bool lnd_usb_touch_read(int *x, int *y);

// A digitizer is connected and decoded.
bool lnd_usb_touch_connected(void);
