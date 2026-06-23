# TokyHero

**Topic:** games · **Secondary:** display-matrix-led, controllers-gamepad · **Complexity:** complex · **Author(s):** root · **Files:** 9

## Objective
"Guitar-Hero"-style timed-press game on the Tokymaker's NeoPixel strip. The strip is treated as a vertical "highway" where coloured notes scroll toward the player; the player must press/touch in time. Nine files span the iterative learning ladder from a 28-block prototype (`tokyhero5.xml`) up to two 1170+ block "mature" variants that use 64-LED `setserialrgb`-driven highways with array-mapped sprite tables.

## Hardware required
- NeoPixel strip via `setserialrgb` / `clrserialrgb` on OUT1=23 — the **scrolling note highway** (up to 64 LEDs in the largest files)
- OLED via `screen_setcursor`, `screen_fillcircle`, `print_screen`, `clear_screen`, `update_screen` — minimal HUD (used only in the smallest sketches)
- Analog input IN1=34 — note-press input
- Capacitive touch TP1=12 (`istouchclicked` / `istouchpressing`) — press input in the prototype
- `timer_every` — note-scroll tick (period varies: 5–100 ms depending on file)

## Key blocks used
- `setserialrgb` (up to 65×) — paint the highway, each call = one LED
- `repeat_counter` (up to 208×) — used heavily as a loop variable for highway scanning
- `math_map` — convert input / colour into LED parameters
- `static_array_set` / `static_array_get` — note timing table (when each note should fire)
- `timer_every` — scroll tick
- `read_input` IN1 — press
- `istouchclicked` / `istouchpressing` (prototype only)
- `controls_repeat_ext` + `repeat_counter` — sweep the strip

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tokyhero_map_color_arraylinked_no_ok.xml` | 1192 | Largest — 65 `setserialrgb`, 22 `static_array_set/get`, array-linked color map. Label says "no ok" — may be the buggy/in-progress one. |
| `xml/tokyhero_map_colours_ok.xml` | 1170 | Mature color-map version. 64 `setserialrgb`, 20 arrays. Working. |
| `xml/tokyhero_mod_array_ok.xml` | 256 | Mid-size "mod array" iteration. 4 `timer_every` (highest in the family). |
| `xml/tokyhero_map_one_colour_ok.xml` | 204 | Single-colour highway, 12 `setserialrgb`. |
| `xml/tokyhero_mod_plus_array_2colors_no_OK.xml` | 136 | Two-colour iteration tagged "no OK" — likely the broken intermediate. |
| `xml/tokyhero_mod_LED_OK.xml` | 116 | LED-only minimal demo (just the scrolling LEDs, no scoring). |
| `xml/tokyhero_mod_plus_array_OK.xml` | 83 | Tiny working "plus array" iteration. |
| `xml/tokyhero_map_no_OK.xml` | 54 | Trivial 4-LED variant tagged "no OK". |
| `xml/tokyhero5.xml` | 28 | Original 28-block prototype. Just one ball moving on OLED + touch. |

This family is a **teaching ladder** showing the same idea (scrolling note highway) at 9 different sizes. Several files are tagged `no_OK` (the author's note that they didn't work) vs `OK` (working).

## MCP relevance
- Best example in this batch of **NeoPixel strip as a scrolling highway** — using `setserialrgb` indices 1..N with per-tick `index += 1` to animate.
- Shows **how arrays back a static colour-map** for note rendering (`static_array_get` → `setserialrgb` colour).
- Demonstrates the **trade-off ladder** from 28-block prototype to 1170-block mature version — useful for an LLM teaching incremental complexity.
- Files explicitly labelled "OK" vs "no OK" are a **rare ground-truth signal** for correctness — the LLM should prefer `_ok` variants as remix sources.

## Snippet (most representative)
Pseudo-summary of the scroll-and-press loop (`tokyhero_map_colours_ok.xml`):
```text
init: static_array_set sets the colour-by-row table (64 entries via repeat_counter)

main_repeat:
  if timer_every(100 ms):
    # shift highway: LED[i] := LED[i-1] for i down from 64 to 1
    new_color = math_map(...)   # next incoming note colour
    setserialrgb(23, 1, color)
    for i in 2..64: setserialrgb(23, i, prev color from array)
  if read_input IN1 > threshold:
    if static_array_get(notes, head) == "expected":
      score++
    clear last LED   # consume the note
```
