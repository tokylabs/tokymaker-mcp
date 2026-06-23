# Warpdrive

**Topic:** games · **Secondary:** — · **Complexity:** advanced · **Author(s):** Community codes · **Files:** 1

## Objective
A "warp tunnel" arcade prototype (WIP). A horizontal phase variable `x` is advanced every tick by `TrueSpeed`; for each of 124 screen columns it computes `y = 15 + Amplitude * sin((x + col) * Hertz)` (and a second wave around y=50), painting one pixel per column to produce twin sinusoidal trails. IN1 maps to a `RotVar` "target" line, TP3 (pin 13) toggles a circle marker drawn at (64, RotVar), and Button A / Button B (pins 0/1) tune speed and amplitude. A `timer_every(10)` gates the redraw so the wave animates at a controlled rate.

## Hardware required
- OLED 128x64 — `clear_screen`, `screen_setcursor`, `screen_drawPixel`, `screen_drawcircle`, `update_screen`
- IN1 (pin 34) analog — `read_input`, `math_map`
- Touchpad TP3 (pin 13) — `istouchclicked`
- Buttons A (pin 0), B (pin 1) — `isbuttonclicked`

## Key blocks used
- `timer_every` (10 ms) — frame gate inside `main_repeat`
- `math_change` `x += TrueSpeed` — phase scroll
- `controls_repeat_ext` (124) — column loop that paints one pixel per screen x
- `math_single` SIN + `math_arithmetic` MULTIPLY — the wave formula
- `math_map` — IN1 (0..100) → RotVar (1..64) cursor line
- `screen_drawPixel`, `screen_drawcircle` — primitives
- `console_print` + `text_join_str_num` — debug HUD (`Hertz=…`)
- `controls_if` chains driving `SpeedAdd`, `Hertz`, `Amplitude`, `DrawCircleBool`, `DrawLineBool`

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/warpdrive_wip_v1.xml` | 124 | Work-in-progress; uses one `timer_every` slot (ID 2 — IDs 0/1 are Ottoky-reserved) |

## MCP relevance
- Strong demo of **parametric drawing inside a per-frame loop**: a tight `controls_repeat_ext` paints a curve column-by-column without storing it.
- Shows **`timer_every` used as a frame-rate clamp**, not as a real "every N ms" event — the body still runs every tick but is gated by the timer's `true` return.
- Demonstrates **boolean flags toggled by touch/button** to add/remove visual layers (`DrawCircleBool`, `DrawLineBool`) — clean pattern for menu-style options inside a game loop.
- Uses `math_single SIN` — confirms it accepts the standard Blockly degrees/radians semantics emitted by the Arduino generator.

## Snippet
```
main_repeat:
  if timerAtEvery(period=10ms):
    clear_screen
    x += TrueSpeed
    if x > 360: x = 0
    RotVar = map(inRead(IN1), 0..100 -> 1..64)
    x2 = 0
    for _ in 1..124:
      x2 += 1
      x3 = x + x2
      y  = 15 + Amplitude * sin(x3 * Hertz)
      screen_setcursor(x2, y);  screen_drawPixel
      y  = 50 + Amplitude * sin(x3 * Hertz)
      screen_setcursor(x2, y);  screen_drawPixel
    if isTouchClicked(TP3): DrawCircleBool = TRUE
    if DrawCircleBool: screen_setcursor(64, RotVar); screen_drawcircle(r=3)
    ...buttonA/B adjust Hertz/Amplitude...
    update_screen
```
