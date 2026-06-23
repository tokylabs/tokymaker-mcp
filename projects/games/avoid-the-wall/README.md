# Avoid the Wall

**Topic:** games · **Secondary:** display-strip-led · **Complexity:** advanced · **Author(s):** root · **Files:** 1

## Objective
Side-scrolling avoid game on the OLED. The player controls a `ship` whose Y coordinate is mapped from an analog input. Three `ball*` obstacles scroll right-to-left across the screen at speed `step`; when one passes off the left edge it is re-seeded at a random position. Score increments per frame. Collision with any wall flips `gameover` true, plays a sound flag, and freezes the loop in a game-over screen. The on-head NeoPixel (pin 18) is used as a status LED — coloured red when alive, cleared on game over.

## Hardware required
- Analog input (`read_input` + `math_mapinput`) for ship control
- Touchpads (TP1/TP2/TP3) — `istouchclicked` for start / replay / fire
- On-head NeoPixel (pin 18) — `setserialrgb`, `clrserialrgb`
- OLED 128x64 — `print_screen`, `screen_setcursor`, `screen_settextsize`, `screen_println`, `screen_fillcircle`, `screen_drawcircle`, `screen_drawline`, `clear_screen`, `update_screen`

## Key blocks used
- `math_mapinput` — analog → ship_y in pixel range
- `math_change` on three `ball*` X variables — scrolling
- `random` — re-seed obstacle Y when off-screen
- `controls_if` + `logic_compare` / `logic_operation` / `logic_negate` — collision (`x` close & `y` close) and reset conditions
- `setserialrgb` / `clrserialrgb` (pin 18) — alive/dead status LED
- `text_join_str_num` — score HUD (`"Score "+score`)
- `screen_drawline` (3x) — wall walls and HUD divider

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/avoidthewall.xml` | 196 | Single program; uses one NeoPixel, three obstacles, three touch inputs, one analog input |

## MCP relevance
- Reference for **multi-obstacle scrolling** with a fixed pool (here 3) — each obstacle has its own `x`, recycled with `random` when it leaves the screen. Cleaner than dynamic allocation, fits Tokymaker's stateless block model.
- Shows the **"flag → game-over screen"** structure: a single `gameover` boolean plus `controls_if` early-out short-circuits the active code each frame.
- Demonstrates how `clrserialrgb(pin=18)` is used to **clear the on-head LED** as a visible game-state indicator (no `updateserialrgb` needed — auto-flush is on because the program never calls `updateserialrgb`).
- Good example of `math_mapinput` directly returning a pixel coordinate — no intermediate variable.

## Snippet
```
# init: ship_y=32, ball1=ball2=ball3=128 (offscreen right), score=0, gameover=FALSE
main_repeat:
  if not gameover:
    clear_screen
    ship_y = map(IN1, 0..100, 0..56)
    screen_setcursor(8, ship_y); screen_fillcircle(r=3)             # ship

    ball1 -= step;  if ball1 < 0: ball1 = 128; ball1_y = random(0..56)
    ball2 -= step;  if ball2 < 0: ball2 = 128; ball2_y = random(0..56)
    ball3 -= step;  if ball3 < 0: ball3 = 128; ball3_y = random(0..56)
    ...draw each ball at (ballN, ballN_y)...

    if  |ballN - 8| < 4 and |ballN_y - ship_y| < 4:
        gameover = TRUE
        clrSerialRgb(18)
    score += 1
    serialRgbSet(18, 1, r=red, g=0, b=0)
    print "Score " + score
    update_screen
  else:
    clear_screen; settextsize(2); println "GAME OVER"; update_screen
```
