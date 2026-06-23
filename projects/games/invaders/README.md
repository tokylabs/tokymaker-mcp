# Invaders

**Topic:** games · **Secondary:** display-matrix-led · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

## Objective
A Space-Invaders style demo. Three invaders are drawn at coordinates `(x1,y1)`, `(x2,y2)`, `(x3,y3)` on the OLED by rendering an 8x8 invader sprite three times per frame at different origins. A boolean `clock` variable toggles every frame to alternate between two sprite frames (the classic "wiggle"), and the OLED is cleared and updated each tick.

## Hardware required
- OLED 128x64 (auto-init from any `screen_*` block) — `clear_screen`, `update_screen`, `screen_setcursor`, `screen_fillcircle`
- Global 8x8 matrix (firmware-allocated) — `matrix_set_all`, `matrix_get`

## Key blocks used
- `main_repeat` — game tick
- `matrix_set_all` — loads one of two 8x8 invader bitmaps into the global matrix
- `matrix_get` — reads each cell so a procedure can paint pixels
- `screen_fillcircle` — draws each "on" pixel of the invader as a small filled disc
- `screen_setcursor` — positions the cursor for each rendered pixel
- `clear_screen` / `update_screen` — double-buffer flush each tick
- `procedures_defnoreturn` — `positions`, `set invader`, `Prepare display`, `clock` factor rendering

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/invaders2.xml` | 78 | Procedural multi-sprite renderer using the 8x8 global matrix as a sprite store |

## MCP relevance
- Shows the **global 8x8 matrix used as a sprite ROM**: load a bitmap with `matrix_set_all`, then read it back with `matrix_get` to paint pixels at an arbitrary screen offset.
- Demonstrates **animation by frame toggling**: a single boolean (`clock`) selects between two `matrix_set_all` payloads inside an if/else, giving cheap 2-frame animation.
- Illustrates **procedure decomposition** in Blockly XML (`positions`, `set invader`, `Prepare display`) — useful pattern when one bitmap must be drawn at several `(x,y)` locations.

## Snippet
Pseudocode of the per-frame loop:

```
main_repeat:
  clear_screen
  size = 2
  call clock              # flip the `clock` boolean
  call set invader        # matrix_set_all with frame A or frame B based on `clock`
  call positions          # for (x1,y1), (x2,y2), (x3,y3): set x,y then call "Prepare display"
  update_screen

# "Prepare display" walks an 8x8 grid and, for each TRUE cell from matrix_get,
# screen_setcursor to (x + col*size, y + row*size) and screen_fillcircle of radius `size`.
```
