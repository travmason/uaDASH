// Board code shared by every target: the button and the backlight in percent. The hardware itself is
// in board.c (ESP32-S3 boards) and board_p4.c (ESP32-P4 boards).

#include "board.h"

#include <driver/gpio.h>

static int s_btn_pin = LND_BTN_BOOT_PIN;

#ifdef LND_LAMP_INPUTS
static const lnd_lamp_input_t s_lamps[] = LND_LAMP_INPUTS;
#define LAMP_COUNT ((int)(sizeof(s_lamps) / sizeof(s_lamps[0])))
#else
static const lnd_lamp_input_t s_lamps[1] = {{GPIO_NUM_NC, ""}};
#define LAMP_COUNT 0
#endif

int lnd_board_lamp_input_count(void)
{
  return LAMP_COUNT;
}

const char *lnd_board_lamp_input_signal(int i)
{
  return i >= 0 && i < LAMP_COUNT ? s_lamps[i].signal : "";
}

bool lnd_board_lamp_input_on(int i)
{
  return i >= 0 && i < LAMP_COUNT && gpio_get_level(s_lamps[i].gpio) == 0;  // optocoupler: low = lamp on
}

void lnd_board_lamp_inputs_init(void)
{
  for (int i = 0; i < LAMP_COUNT; i++)
  {
    const gpio_config_t io = {
        .pin_bit_mask = 1ULL << s_lamps[i].gpio,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
    };
    gpio_config(&io);
  }
}

bool lnd_board_lamp_input_pin(int gpio)
{
  for (int i = 0; i < LAMP_COUNT; i++)
  {
    if (s_lamps[i].gpio == gpio)
    {
      return true;
    }
  }
  return false;
}

void lnd_board_backlight_set_pct(int pct)
{
  if (pct < 0)
  {
    pct = 0;
  }
  else if (pct > 100)
  {
    pct = 100;
  }
  lnd_board_backlight_set(LND_BACKLIGHT_MIN + (LND_BACKLIGHT_MAX - LND_BACKLIGHT_MIN) * pct / 100);
}

int lnd_board_backlight_get_pct(void)
{
  return (lnd_board_backlight_get() - LND_BACKLIGHT_MIN) * 100 / (LND_BACKLIGHT_MAX - LND_BACKLIGHT_MIN);
}

bool lnd_board_btn_pressed(void)
{
  return gpio_get_level(s_btn_pin) == 0;
}

int lnd_board_btn_get_pin(void)
{
  return s_btn_pin;
}

bool lnd_board_btn_set_pin(int gpio)
{
  // 0 in the settings means "the board's own button" (the settings default): GPIO0 (BOOT) on the S3
  // boards, GPIO14 on the P4 board, where GPIO0 is an ordinary pin and BOOT is taken by Ethernet.
  if (gpio == 0)
  {
    gpio = LND_BTN_BOOT_PIN;
  }
  if (lnd_board_pin_reserved(gpio))
  {
    return false;
  }
  gpio_config_t btn = {
      .pin_bit_mask = 1ULL << gpio,
      .mode = GPIO_MODE_INPUT,
      .pull_up_en = GPIO_PULLUP_ENABLE,
  };
  if (gpio_config(&btn) != ESP_OK)
  {
    return false;
  }
  s_btn_pin = gpio;
  return true;
}
