# TokyPong

**Topic:** games · **Secondary:** display-matrix-led, controllers-gamepad · **Complexity:** complex · **Author(s):** Community codes, root, tracy · **Files:** 6

## Objective
Pong-style paddle game on the Tokymaker. Multiple authors produced six variants spanning two rendering targets: **OLED-screen Pong** (small Community/loco builds) and **LED-matrix / NeoPixel-strip Pong** (Tracy's `pong2.8`, `pong_20`, `tokypongled` line). The bigger Tracy builds also wire in **WiFi + Adafruit IO** for remote score posting and **3 independent `timer_every` clocks** for ball / paddle / network ticking.

## Hardware required
- OLED display via `screen_setcursor` / `screen_drawcircle` / `screen_drawline` / `print_screen` / `update_screen`
- NeoPixel strips via `setserialrgb` / `clrserialrgb` on OUT1=23, OUT3=25 (in Tracy's builds); pin 18 on-head NeoPixel
- 8×8 matrix via `matrix_set_all` / `matrix_get` (Tracy's LED-matrix builds use this 18–61 times per file as a sprite-table)
- Analog input IN1=34 (paddle position, mapped through `math_map`); IN3=32 secondary control in pong2.8
- Capacitive touch TP1=12, TP2=14, TP3=13 (Tracy: 3 touch pads; loco/Community variants use 0 or 1)
- WiFi + Adafruit IO via `wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iotplatform_getdata`, `iot_isconnected` — only in Tracy's `pong2.8_4.2.xml` and `pong_20.xml`

## Key blocks used
- `main_repeat` — game loop (Tracy splits into multiple `main_repeat` instances — 3 in `pong2.8`)
- `timer_every` (1 ms, 3 ms, 60 ms in `pong2.8`) — independent ball, paddle, network clocks
- `matrix_set_all` (8×8 sprite-table draw) — used 61× in `pong2.8`, 21× in `pong_20`, 18× in `tokypongled_v1.0` for animation frames
- `matrix_get` — collision check against background sprites
- `setserialrgb` / `clrserialrgb` — supplemental NeoPixel side-bar (score / paddle highlight)
- `read_input` (IN1, IN3) + `math_map` — analog paddle position
- `istouchclicked` (TP1/TP2/TP3) — paddle buttons in screen-Pong variants
- `procedures_defnoreturn` / `procedures_callnoreturn` — Tracy's `pong2.8` defines 41 sub-procedures (heavy procedural decomposition)
- `repeat_until` / `wait_until` — countdown / pause loops
- IoT: `wifi_set`, `iotplatform_login/publish/getdata`, `iot_isconnected`

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/pong2.8_4.2.xml` | 3254 | Tracy's flagship. Matrix + NeoPixel + OLED + IoT. 3 `main_repeat`, 3 `timer_every`, 41 procedures, 61 `matrix_set_all`. |
| `xml/pong_20.xml` | 1772 | Tracy mid-version. Matrix + NeoPixel + IoT. 1 `main_repeat`, 3 `timer_every`, 3 procedures. |
| `xml/tokypongled_v1.0.xml` | 1054 | Tracy LED-only. Matrix + NeoPixel, no IoT. 1 `main_repeat`, no timers, 18 `matrix_set_all`. |
| `xml/tokypong_may19.xml` | 482 | Community OLED-only Pong. 1 `main_repeat`, no matrix/IoT/timers. |
| `xml/tokypong_v2.xml` | 481 | Community v2 — nearly identical to `_may19` (1-block diff). |
| `xml/loco-pong-2.xml` | 132 | `root` minimal demo — ball bouncing on OLED only. No matrix, no NeoPixel, no IoT. |

## MCP relevance
- Shows the full **complexity spectrum for "Pong"** — from a 132-block OLED bouncing ball (`loco-pong-2`) to a 3254-block multi-clock IoT-enabled matrix game (`pong2.8`). Useful for an LLM picking the right scope to a user request.
- Demonstrates the **8×8 matrix sprite-table idiom** via `matrix_set_all`: each call defines one frame's bitmap, and the code switches frames per tick.
- Demonstrates **multi-`timer_every`** with very different periods (1 ms, 3 ms, 60 ms) for ball / paddle / network — useful template for "different things at different rates".
- Shows **procedural decomposition at scale** — `pong2.8` has 41 user procedures, the largest in this batch — a good reference for a maintainable Tokymaker program.
- Demonstrates **IoT as score-publish** in a real game loop, gated by `iot_isconnected`.

## Snippet (most representative)
The 1-ms ball clock (translated from `pong2.8`):
```text
if timer_every(1 ms):
  ball_x += vx; ball_y += vy
  if matrix_get(ball_x, ball_y): bounce  # collision with brick/paddle pixel
  if ball_x out of bounds: score++ or game_over
  matrix_set_all(<frame for new positions>)

if timer_every(3 ms):
  paddle_y = math_map(read_input IN1, 0, 100, 1, 8)
  redraw paddle row in matrix

if timer_every(60 ms):
  if iot_isconnected: iotplatform_publish("pong_score", score)
```
