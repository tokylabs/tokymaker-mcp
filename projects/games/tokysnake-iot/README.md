# TokySnake — IoT

**Topic:** games · **Secondary:** display-matrix-led, display-strip-led, iot · **Complexity:** complex · **Author(s):** Community codes · **Files:** 4

## Objective
Same Snake game as the sibling `tokysnake` family, extended with Adafruit-IO MQTT integration. Posts events (e.g. score) on `iotplatform_publish` and pulls remote data via `iotplatform_getdata`; `iot_isconnected` gates the IoT path so the game stays playable offline.

## Hardware required
- OLED display via `print_screen` / `screen_setcursor` / `screen_drawcircle` / `update_screen`
- Three NeoPixel strips on OUT1=23, OUT2=26, OUT3=25
- On-head NeoPixel pin 18
- Analog inputs IN1=34, IN2=33, IN5=39 (one variant uses IN4=39 — see notes)
- Capacitive touch TP1=12
- OUT5=5 / pin 27 — game-over actuator
- WiFi + Adafruit IO MQTT via `wifi_set` + `iotplatform_login` + `iotplatform_publish` + `iotplatform_getdata` + `iot_isconnected`

## Key blocks used
All key blocks from the base `tokysnake` family plus:
- `wifi_set` — SSID/password (setup-only)
- `iotplatform_login` — Adafruit IO `io.adafruit.com:1883` user/key
- `iotplatform_publish` — push score / event on game-over
- `iotplatform_getdata` — subscribe to a feed (e.g. remote command)
- `iot_isconnected` — guards IoT calls inside the main loop
- Three `timer_every` instances in newer variants (one for snake-step, presumably others for network heartbeat / UI)

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tokysnake_iotv3_nov3a.xml` | 2643 | Latest — most blocks, 3 timers, 11 `clrserialrgb` |
| `xml/tokysnake_iotv3_in4_nov02.xml` | 2631 | IN4 variant (uses IN4=39 routing), 3 timers |
| `xml/tokysnake_iotv3_oct18.xml` | 2631 | Oct 18 baseline of the IN4 series |
| `xml/tokysnake_final_forv3iot_sept27.xml` | 2618 | Earliest IoT build, only 1 `timer_every`, 8 `clrserialrgb` |

All four share the same core: one `main_repeat`, one IoT publish/subscribe pair, and the same 3-NeoPixel-strip rendering as the base family. Differences are routing tweaks (which IN provides the direction input), number of `timer_every` instances (1 → 3), and incremental polish (extra `print_screen` / `screen_settextsize` / `clrserialrgb` calls for HUD).

## MCP relevance
- Canonical example of **adding IoT to an existing game** without restructuring the game loop — the IoT blocks are gated by `iot_isconnected` and called only on score change.
- Shows the **WiFi + Adafruit IO bootstrap pattern**: a single `wifi_set` + `iotplatform_login` pair drives the setup-time MQTT bring-up, after which `iotplatform_publish`/`getdata` are free to use anywhere.
- Demonstrates **multi-`timer_every`** usage (3 timers in the Nov variants) — useful template for "split the loop into independent clocks".
- Reference for **how to make IoT optional**: every IoT side-effect is wrapped in `if iot_isconnected` so the game degrades gracefully.

## Snippet (most representative)
Pseudo-summary of the IoT extension:
```text
setup (implicit, from wifi_set + iotplatform_login blocks):
  wifiStart("ssid","pass")
  mqttSetServer("io.adafruit.com",1883)
  mqttSetUsr("user","key"); mqttStart()
  mqttAddSubscribe("snake_cmd")

main_repeat:
  ... (same Snake logic as base tokysnake)
  if game_over and iot_isconnected:
    iotplatform_publish("snake_score", score)
  if iot_isconnected:
    remote = iotplatform_getdata("snake_cmd")
    if remote == "reset": reset game
```
