# Hello Screen
**Topic:** display · **Complexity:** beginner · **Author(s):** tokymaker-mcp · **Files:** 1

## Objective
The smallest useful OLED animation: a circle that pulses outward from the
center of the 128x64 screen, resetting when it reaches the edge. This is the
**canonical first program** for any "draw something / make an animation on the
screen" request — clone it and adapt the shape, position, or timing.

## Hardware required
- OLED 128x64 I2C @ 0x3D — only. No sensors, no NeoPixel, no shields.

## Key blocks used
- `main_repeat` — the animation loop.
- `clear_screen` — wipe the buffer each frame (without this the circles stack).
- `screen_setcursor` — set the draw origin in pixel coords (x 1–128, y 1–64).
  Here `(64, 32)` = screen center.
- `screen_drawcircle` — outline circle of the given radius **at the cursor**.
  ⚠️ Block id is **lowercase** — `screen_drawcircle`, not `screen_drawCircle`.
  A wrong-case id passes local generation but fails at the cloud compile step.
- `update_screen` — flush the buffer to the physical OLED. Nothing appears
  until you call this.
- `math_change` — grow the radius each frame (`radius += 2`).
- `controls_if` + `logic_compare` — reset `radius` to 1 once it exceeds 30.
- `delayms` — frame timing (80 ms ≈ 12 fps).

## Files in this family
| File | Blocks | Author | Complexity |
|------|--------|--------|------------|
| `xml/hello-screen.xml` | 20 | tokymaker-mcp | beginner |

## MCP relevance
This is the **reference clone-and-adapt target** for screen work. It is
deliberately tiny and was **validated end-to-end**: 20 blocks → clean validate
→ 3964-byte patch from the cloud compiler → flashed to a real Tokymaker 5.0 in
~2 s with zero retries.

Use it to teach the core OLED draw loop, which is the same for every screen
program:

```
clear_screen          # wipe last frame
setcursor(x, y)       # where to draw
<draw primitive>      # circle / line / pixel / text
update_screen         # flush to the panel
<advance state>       # move/grow/recolor for next frame
delayms(ms)           # frame rate
```

### Adapting it
- **Filled circle** → swap `screen_drawcircle` for `screen_fillcircle`.
- **Bouncing dot** → keep a position variable, add/subtract each frame, flip
  direction at the edges (see `art/dvd-bouncer` for the full pattern).
- **Text** → replace the draw block with `print_screen` after `setcursor`.
- **Faster/slower** → change the `delayms` value; **bigger** → raise the
  `radius > 30` threshold (max ~32 before it clips the 64-px-tall screen).

## Snippet (concept)
```
radius = 1
repeat forever:
    clear_screen
    setcursor(64, 32)
    drawcircle(radius)
    update_screen
    radius += 2
    if radius > 30: radius = 1
    delay 80 ms
```

See `DEEP.md` for the exact block tree, the cursor/coordinate model, and the
common mistakes that make a screen program compile locally but fail in the
cloud.
