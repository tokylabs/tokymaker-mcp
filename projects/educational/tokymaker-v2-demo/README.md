# tokymaker-v2-demo
**Topic:** educational-basics · **Secondary:** display-matrix-led · **Complexity:** complex · **Author(s):** tracy · **Files:** 1 · **Hero:** yes (see `DEEP.md`)

## Concept taught
Animated TOKYMAKER splash-screen — letter-by-letter custom-glyph rendering on the OLED, with shadow, slide and arc effects, controlled by the two onboard buttons.

## Hardware required
- OLED 128×64
- Onboard buttons A and B

## Key blocks used
`static_array_set` (×301 — glyph pixel tables), `static_array_get`, `screen_drawline`, `screen_drawPixel`, `screen_drawcircle`, `screen_setcursor`, `screen_settextsize`, `clear_screen`, `update_screen`, `isbuttonclicked`, `repeat_counter`, `controls_repeat_ext`, `repeat_until`, `procedures_defnoreturn`, `math_change`, `console_print`

## Files in this family
| File | Author | Complexity | Notes |
|---|---|---|---|
| `xml/tokymaker_v2_2.xml` | tracy | complex | 1585 blocks; splash + 9 per-letter procedures (T, O, K, Y, M, A, E, R + helpers) |

## What an LLM should learn from this
- **Glyph table in global arrays**: with no built-in custom-font support, the demo pre-loads pixel-coordinate tables into the 10 global static arrays (A..G,X,Y,Z) via 300+ `static_array_set` calls in `init`, then each per-letter procedure iterates with `repeat_counter` to draw from those tables.
- **Procedure-per-letter decomposition**: every letter is its own `procedures_defnoreturn` (`T`, `O`, `K`, `Y`, `M`, `A`, `E`, `R`), plus shared helpers `draw`, `draw_core`, `draw_arc`, `bump`, `offset`, `drawLowerShadowO`, `drawUpperShadowO`. Combined via `splashControls` / `splashSlowBorder`.
- **Button-driven scene control**: `checkButtons` polls `isbuttonclicked(A)` / `isbuttonclicked(B)` to advance / restart the splash sequence — a clean pattern for menu / step-through demos.

## Snippet
See `DEEP.md` for the full breakdown.
