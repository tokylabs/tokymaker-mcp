# Pomodoro
**Topic:** clock-timer · **Secondary:** display-oled, iot · **Complexity:** advanced → complex · **Author(s):** pomodoro (Javier and Tokymaker2 variants) · **Files:** 2

## Objective
Two Pomodoro-style focus timers. Both use `timer_every(60, seconds)` ticks to count minutes of "busy" vs "free" time, display a circular face on the OLED, and play a buzzer alert. The Tokymaker2 variant additionally publishes status to the Tokymaker IoT platform.

## Hardware required
- Buzzer on an OUT pin (`playnote`, `muteout`).
- OLED screen — used heavily for the analog-style face (`screen_drawcircle`) and labels (`screen_println`).
- Touch buttons (`istouchpressing`, `istouchclicked`) for start / mode-switch.
- NeoPixel for status (`setserialrgb`, `clrserialrgb`).
- WiFi + IoT (Tokymaker2 variant only): `wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iot_isconnected`.

## Key blocks used
`main_repeat`, `timer_every`, `procedures_defnoreturn` (`count`, `check to free`, `check to busy`, `splash`, `menu*`, `too much work*`), `controls_if`, `logic_compare`, `logic_boolean`, `logic_operation`, `math_arithmetic`, `math_change`, `clear_screen`, `print_screen`, `screen_drawcircle`, `screen_setcursor`, `screen_println`, `screen_settextsize`, `update_screen`, `playnote`, `muteout`, `setserialrgb`, `clrserialrgb`, `istouchpressing`, `istouchclicked`, `iotplatform_publish`, `iotplatform_login`, `iot_isconnected`, `wifi_set`, `text_join_str_num`.

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/pomodoro_javier.xml` | Larger UI variant with multiple `Menu*` and `splash` procedures, `screen_drawcircle` face, 3× `timer_every(60, 1000)` minute ticks. No IoT publishing. | 560 | complex |
| `xml/pomodoro_tokymaker2.xml` | Compact variant: 1× `timer_every(60, 1000)` minute tick plus 2× `timer_every(1000, ms)` faster ticks, 6× `iotplatform_publish` calls reporting state to the cloud. | 223 | advanced |

## Timer cadences observed
- `timer_every(period=60, unit=1000)` → "every 60 seconds" minute counter (both files).
- `timer_every(period=1000, unit=1)` → "every 1000 ms" general loop tick (Tokymaker2 only).

## MCP relevance
Reference implementation of the **Tokymaker time-budget loop**: increment counters inside `timer_every` rather than busy-waiting with `delayms`. Both variants stay well under the 12-timer cap (max 3 timers in use). Note that `timer_every` IDs 0 and 1 are reserved for Ottoky, so any new timer added here becomes ID ≥ 2. `muteout` is called when transitioning between modes — same firmware **tone-0 bug** caveat applies.

## Snippet (Tokymaker2 core)
```text
main_repeat:
  if timer_every(60, seconds):    # minute tick
      min += 1
      if state == BUSY: busy_time += 1
      else:             free_time += 1
      iotplatform_publish("min", min)
  if timer_every(1000, ms):       # display refresh
      clear_screen()
      print_screen(text_join_str_num("Min: ", min))
      update_screen()
  if istouchclicked(btn):
      # toggle BUSY/FREE state, beep
      playnote(out, octave, note)
```
