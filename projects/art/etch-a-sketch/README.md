# Etch-a-Sketch
**Topic:** art-decoration · **Secondary:** controllers-gamepad · **Complexity:** basic · **Author(s):** root · **Files:** 1

## Objective
A digital Etch-a-Sketch: two analog inputs (potentiometers or joystick axes) drive the (x, y) cursor; pressing the touch input draws the pixel and the cursor traces a path on the OLED.

## Hardware required
- OLED 128x64 I2C @ 0x3D.
- Two analog inputs (potentiometers / joystick axes) — for x and y position.
- Touch input — gates whether to draw (or to lift the pen).

## Key blocks used
- `read_input` (analog x2) — joystick axes.
- `istouchpressing` — pen-down test.
- `math_mapinput` — analog 0..1023 → screen 0..127 (x) / 0..63 (y).
- `screen_drawPixel(x, y, color)` — set the pixel.
- `clear_screen` — fresh canvas on reset.
- `print_screen` + `update_screen` — flush.
- `screen_setcursor` + `screen_settextsize` — label / hint text.

## Files in this family
| File | Blocks | Author | Complexity |
|------|--------|--------|------------|
| `xml/etch-a-sketch.xml` | 23 | root | basic |

## MCP relevance
Minimal interactive drawing demo. The persistence comes from **never clearing the screen** during normal operation — `screen_drawPixel` accumulates into the OLED pixel buffer between `update_screen` calls. `clear_screen` is only invoked on an explicit reset path (typically holding a button).

Pattern stack:
- Analog input → `math_mapinput` → screen coordinate.
- `istouchpressing` → conditional `screen_drawPixel`.
- No `clear_screen` per frame (persistent canvas).
- `print_screen` + `update_screen` flush each iteration so the trail appears live.

## Snippet (concept)
```
main_repeat:
  x = map(read_input(pot_x), 0..1023, 0..127)
  y = map(read_input(pot_y), 0..1023, 0..63)
  if istouchpressing(): screen_drawPixel(x, y, 1)
  print_screen; update_screen
  delayms(10)
```
