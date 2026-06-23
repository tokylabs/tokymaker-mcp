# Splash
**Topic:** art-decoration · **Complexity:** advanced · **Author(s):** tracy · **Files:** 1

## Objective
A 194-block intro/splash animation drawn on the OLED 128x64. Used at program start to display a logo, branding, or "loading" sequence before the main program begins.

## Hardware required
- OLED 128x64 I2C @ 0x3D — only.

## Key blocks used
- `clear_screen` — wipe between phases.
- `screen_drawPixel`, `screen_drawline`, `screen_println` — primary drawing primitives.
- `screen_setcursor`, `screen_settextsize` — text placement and sizing.
- `print_screen` + `update_screen` — buffer flush.
- `procedures_defnoreturn` / `procedures_callnoreturn` — animation phases factored into reusable subroutines.
- `controls_repeat_ext`, `controls_if`, `math_arithmetic` — frame-by-frame state evolution.

## Files in this family
| File | Blocks | Author | Complexity |
|------|--------|--------|------------|
| `xml/splash1.xml` | 194 | tracy | advanced |

## MCP relevance
Reference for **multi-phase OLED animation with procedural decomposition**. The 194-block size comes from breaking the splash into several `procedures_defnoreturn` subroutines (e.g. `draw_frame_1`, `draw_frame_2`, `transition`), each called sequentially. This is a useful pattern for any time-sequenced animation:
- Each phase is its own procedure.
- A top-level `main_repeat` (or one-shot start) calls them in order.
- Procedures manage their own `clear_screen` / shape draws / `print_screen` / `update_screen` and a `delayms` for timing.

## Snippet (concept)
```
draw_phase_1()   # logo appears
delayms(500)
draw_phase_2()   # logo grows
delayms(500)
draw_phase_3()   # text underneath
delayms(1500)
```

See `DEEP.md` for the per-phase block layout, line-drawn vs text-rendered elements, and timing tuning.
