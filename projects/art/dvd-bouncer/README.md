# DVD Bouncer
**Topic:** art-decoration · **Secondary:** display-matrix-led · **Complexity:** intermediate · **Author(s):** root · **Files:** 2

## Objective
Classic "DVD logo bouncing off the edges" screensaver, drawn on the OLED 128x64. A label ("DVD" or similar text) translates frame-by-frame; when its bounding box hits an edge, the velocity component on that axis inverts.

## Hardware required
- OLED 128x64 I2C @ 0x3D — only.

## Key blocks used
- `clear_screen` — wipe the buffer each frame.
- `screen_setcursor(x, y)` + `screen_settextsize` + (the program writes text via the standard text pipeline; on this firmware the label is positioned via cursor and rendered with `screen_println` and/or shape primitives).
- `screen_drawcircle` — used in one variant to draw a logo dot.
- `print_screen` + `update_screen` — double-buffer flush.
- `math_change`, `logic_compare`, `logic_operation` — velocity update and edge collision detection.

## Files in this family
| File | Blocks | Author | Notes |
|------|--------|--------|-------|
| `xml/dvd-player.xml` | 45 | root | Working bouncer |
| `xml/dvd-player_bounce_not_finished.xml` | 66 | root | Incomplete WIP variant |

## MCP relevance
Minimal example of a **2D translating sprite with edge-collision reflection**, useful as a template for screensavers, game balls, and other bouncing animations. Demonstrates:
- Per-frame state (`x`, `y`, `vx`, `vy`).
- `controls_if` + `logic_operation OR` to test all four edges.
- `math_change` to advance position.
- `clear_screen` + draw + `print_screen` + `update_screen` double-buffer pattern.

## Snippet (concept)
```
main_repeat:
  x = x + vx
  y = y + vy
  if x <= 0 or x >= 128 - w: vx = -vx
  if y <= 0 or y >= 64 - h: vy = -vy
  clear_screen
  screen_setcursor(x, y); screen_settextsize(1); println("DVD")
  print_screen; update_screen
```
