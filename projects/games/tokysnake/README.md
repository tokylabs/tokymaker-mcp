# TokySnake

**Topic:** games · **Secondary:** display-matrix-led, display-strip-led, iot · **Complexity:** complex · **Author(s):** Ben, Community codes, granada · **Files:** 7

## Objective
Classic Snake on the Tokymaker. The snake body is rendered across three external NeoPixel strips wired to OUT1/OUT2/OUT3 acting as a low-resolution playfield, while the OLED shows score/status. Direction comes from analog inputs (IN1/IN2/IN5) plus a touchpad (TP1) for reset. Body cells live in a `static_array` ring buffer; collisions and food spawning use random + array lookups.

## Hardware required
- OLED display via `print_screen` / `screen_setcursor` / `screen_drawcircle` / `update_screen` (I2C 0x3D)
- Three NeoPixel strips on OUT1=23, OUT2=26, OUT3=25 via `setserialrgb` / `clrserialrgb`
- On-head NeoPixel on pin 18 (status pixel)
- Analog inputs IN1=34, IN2=33, IN5=39 via `read_input`
- Capacitive touch TP1=12 via `istouchclicked`
- One additional output on OUT5=5 / pin 27 — used for game-over feedback (`outservo`, `output`)
- `timer_every` (period=10 ms) drives the simulation tick

## Key blocks used
- `main_repeat` — top-level loop (50 ms tick)
- `timer_every` (10 ms) — advances snake one step
- `setserialrgb` / `clrserialrgb` — draw body + food across 3 strips
- `read_input` — joystick-like direction selection
- `istouchclicked` (TP1) — start / reset
- `static_array_set` / `static_array_get` — snake body coordinate ring buffer
- `print_screen`, `screen_setcursor`, `screen_settextsize`, `screen_drawcircle`, `update_screen` — score HUD
- `outservo` / `output` — game-over actuator
- `repeat_counter` — animation timing inside `main_repeat`

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tokysnake_v5_20220429.xml` | 2566 | Ben v5 latest; identical block fingerprint to `snake.xml`. |
| `xml/snake.xml` | 2566 | granada copy — same layout as v5_20220429. |
| `xml/tokysnake_v5_20220425.xml` | 2565 | Ben v5, 4 days earlier — 1-block diff. |
| `xml/tokysnake_final_forv3_sept25.xml` | 2556 | Community "final for V3" Sept 25 build. |
| `xml/tokysnake_final_forv3_sept21.xml` | 2552 | Sept 21 build. |
| `xml/tokysnake_final_forv3.xml` | 2527 | Undated V3 final. |
| `xml/tokysnake_final_forv3_sept20.xml` | 2527 | Sept 20 build (same block count as undated). |

All seven share the same architecture (one `main_repeat`, one `timer_every`, 56–60 `setserialrgb` calls, 8 `screen_drawcircle`, identical pin map). Inter-version differences are cosmetic/scoring tweaks (a few extra `screen_settextsize`, `logic_operation`, `print_screen`).

## MCP relevance
- Canonical example of the **3-strip-as-grid pattern**: addressing OUT1/OUT2/OUT3 NeoPixel strips by computed `index` to fake a 2-D playfield without the 8×8 matrix.
- Demonstrates **`static_array` as a snake body ring buffer** (10 global arrays × 16 slots; the program threads multiple arrays for >16 segments).
- Shows the **`main_repeat` + `timer_every` cooperative scheduling pair** — input/HUD in main, simulation step in timer.
- Pin layout (OUT1/2/3 NeoPixels + OUT5 actuator + IN1/IN2/IN5 analog + TP1 touch) is a useful "maxed-out IO" reference.

## Snippet (most representative)
Pseudo-summary of the per-tick advance (translated from XML):
```text
main_repeat:
  if istouchclicked(TP1): reset game
  dir = decode(read_input IN1, IN2, IN5)
  if timer_every(10 ms):
    head_x += dx; head_y += dy
    if head == food:        grow; new food = random; score++
    elif out_of_bounds or hits body:  game_over -> outservo, output
    static_array_set(body, tail_idx, head)
    advance tail_idx (ring)
  # render
  clrserialrgb(23); clrserialrgb(26); clrserialrgb(25)
  for each body[i]: setserialrgb(strip_for_y[i], r,g,b, x_index)
  setserialrgb(food_strip, food_color, food_index)
  screen_setcursor(...); print_screen("Score: " + score); update_screen()
```
