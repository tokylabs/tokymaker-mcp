# Asteroids

**Topic:** games · **Secondary:** arrays · **Complexity:** advanced · **Author(s):** root · **Files:** 1

## Objective
Scrolling-asteroids field rendered on the OLED. Two of the firmware's static arrays are used as parallel `x[16]`, `y[16]` coordinate buffers for 16 asteroid particles. Each tick every asteroid's `x` advances; when `x` reaches 128 it wraps. A `display` procedure clears the screen, walks the 16-slot array, and draws each asteroid as a small filled circle. The XML also contains a disabled `check collision` procedure and a disabled second `main_repeat` (game-over / ship-input variant) — the active program is the rendering demo.

## Hardware required
- OLED 128x64 — `clear_screen`, `screen_setcursor`, `screen_fillcircle`, `update_screen`, `print_screen`, `screen_settextsize`, `screen_println`
- Global static arrays X (id 7) and Y (id 8) — `static_array_set`, `static_array_get`

## Key blocks used
- `controls_repeat_ext` + `repeat_counter` — `for i in 1..16` walks the asteroid table
- `static_array_set` / `static_array_get` (name=7 → X, name=8 → Y) — coordinate buffers
- `random` (0..64) — initial y-positions
- `math_change` (DELTA=1 on `x`) — scroll step
- `procedures_callnoreturn display` — render pass: clear, draw 16 circles, update
- `math_mapinput` (IN1) — wired in the disabled variant for ship_y control
- `main_repeat` — outer frame loop
- `text_join_str_num` — score overlay (in disabled variant)

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/asteroids_rob_array.xml` | 139 | One active program (array-based scroller) plus a disabled second main_repeat and a disabled `check collision` proc |

## MCP relevance
- Canonical **"firmware-allocated arrays as a particle pool"** pattern: two of the 10 16-element arrays act as parallel `x[]`, `y[]`.
- Shows `repeat_counter` used as the **array index** inside `controls_repeat_ext` — the standard Tokymaker way to write a `for` loop over an array.
- Illustrates that XML files can carry **disabled blocks** (`disabled="true"`) for "next iteration" code the user kept around — when authoring, the LLM should respect `disabled` attributes and not assume every top-level stack runs.

## Snippet
```
# setup: counter=0, x=1
#   for 16: array[X][counter++] = random(0..64)   # asteroid x-positions seeded
#   for 16: array[Y][counter++] = 0               # asteroid y-positions zeroed (re-used as the SCROLLING x in the loop)
main_repeat:
  for _ in 1..128:                # scroll for 128 ticks then reset x
    for i in 1..16:               # advance each particle and re-store
      x = x + 1
      array[Y][x] = array[Y][x] + 1
    call display                  # clear, draw 16 fillcircles, update
  x = 1
```

> Note: arrays are 1-based via `repeat_counter`; firmware indexes them as `(U8)(index-1)`.
