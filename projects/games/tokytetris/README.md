# TokyTetris

**Topic:** games · **Secondary:** display-matrix-led, controllers-gamepad · **Complexity:** complex · **Author(s):** Ben, root · **Files:** 3

## Objective
A complete Tetris implementation on the Tokymaker. Tetrominoes fall on the 8×8 matrix (used as a 2-D playfield, *not* an actual 8×8 Tetris board — the matrix is used as a sprite source while the logical grid lives in `static_array`s) and analog inputs steer them. The OLED shows score / next-piece. Heavy `console_print` debug instrumentation (180+ calls per file) makes this family also a great example of in-program diagnostic logging.

## Hardware required
- 8×8 LED matrix via `matrix_set_one`, `matrix_set_all`, `matrix_get` (used 3 + 1 + 6 times respectively per file)
- OLED via `print_screen`, `screen_setcursor`, `screen_settextsize`, `screen_drawline`, `screen_drawcircle`, `update_screen`
- NeoPixel via `setserialrgb` / `clrserialrgb` on OUT1=23 (status / accent)
- On-head NeoPixel pin 18
- Analog inputs IN1=34 (rotate), IN2=33 (left), IN3=32 (right), IN4=39 (drop), IN5=35 (auxiliary)
- Capacitive touch TP1=12 (`istouchpressing` in the latest variant)
- USB serial / OLED-console output via `console_print` (180–198× per file) — heavy diagnostic use

## Key blocks used
- `main_repeat` — single top-level loop
- `matrix_set_one` (3×), `matrix_set_all` (1×), `matrix_get` (6×) — playfield rendering + collision queries
- `static_array_set` (272×) / `static_array_get` (86×) — the logical Tetris grid + piece tables stored across multiple static arrays
- `procedures_defnoreturn` (15) + `procedures_callnoreturn` (44) — `rotatePiece`, `lockPiece`, `clearLines`, etc.
- `read_input` IN1..IN5 — multi-axis analog control
- `repeat_counter` (80×) — used as the falling-tick clock inside `main_repeat`
- `console_print` (180+) — diagnostic logging of piece coords, line clears, scores
- `text` (200+) — labels for `console_print` / `print_screen`

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tokytetris_v5_modified_aug29_4.2.xml` | 3810 | Latest, by root. +22 `read_input` (most), +1 `istouchpressing` (the only file with touch). |
| `xml/tokytetris_v5_aug11_final_4.2.xml` | 3714 | Ben Aug 11 "final". 13 `read_input`. |
| `xml/tokytetris_v5_july25a_4.2.xml` | 3604 | Ben earliest, July 25. Only 1 `read_input` — pre-multi-axis-control. |

All three share the same skeleton (1 `main_repeat`, 15 procedures, identical 272 `static_array_set` count for the grid). Differences: control wiring (Aug 29 has the touch button), HUD polish, debug logging volume.

## MCP relevance
- Reference for **logical grid in `static_array`** — the 8×8 LED matrix is too small to be a true Tetris board, so the grid is stored in arrays and the matrix is used as a partial viewport.
- Shows **multi-analog control** — five `read_input`s for distinct game actions (rotate / left / right / drop / aux).
- Demonstrates **`procedures_defnoreturn` for game subsystems** — 15 procedures for rotation / line-clear / lock / spawn.
- Heavy **`console_print` instrumentation** — useful template for an LLM that needs to teach diagnostic logging on Tokymaker.
- Shows the **`repeat_counter` as a falling-tick clock** pattern (no `timer_every` used).

## Snippet (most representative)
Pseudo-summary of the falling-tick loop (translated from XML):
```text
main_repeat:
  read_input IN1..IN5 -> rotate / dx / drop_request
  if repeat_counter mod TICK_DIVISOR == 0:
    piece.y += 1
    if collides(piece.y+1, grid):
      lockPiece()
      clearLines()
      spawnNextPiece()
  draw_grid_to_matrix()       # walks the static_array, calls matrix_set_one
  draw_hud_to_oled()           # score, next piece
  if score change: console_print("score:", score)
```
