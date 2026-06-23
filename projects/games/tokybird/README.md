# TokyBird

**Topic:** games · **Secondary:** display-strip-led, audio-music · **Complexity:** advanced · **Author(s):** Community codes, root · **Files:** 2

## Objective
A Flappy-Bird-style game on the Tokymaker. The bird is a circle on the OLED; pipes are line pairs scrolling left; a touch (`istouchclicked` TP1 in `tokybird_sept15`) or an analog input (IN1=34 in `tokybird3`) makes the bird flap. `tokybird3` adds **audio feedback** (`playnote` ×2 + `muteout`) and a status NeoPixel; `_sept15` is the silent Community baseline.

## Hardware required
- OLED via `screen_drawline` (pipes, ground), `screen_fillcircle` (bird), `screen_setcursor`, `print_screen` (score), `update_screen`, `clear_screen`
- Analog input IN1=34 — flap input (tokybird3) via `read_input`
- Capacitive touch TP1=12 (`istouchclicked`) — flap input (tokybird_sept15)
- NeoPixel via `setserialrgb` / `clrserialrgb` on OUT1=23 — status / score pixel (tokybird3 only)
- Audio via `playnote` and `muteout` on OUT5=27 — flap-chirp / mute (tokybird3 only)
- `timer_every` (period=5 ms in tokybird3) — physics tick

## Key blocks used
- `main_repeat` — single top loop
- `timer_every` — physics step
- `screen_drawline` (6 per file) — pipe pairs
- `screen_fillcircle` — bird body
- `read_input` IN1 (tokybird3) or `istouchclicked` TP1 (sept15) — flap
- `static_array_set` (4) / `static_array_get` (19) — pipe x-positions stored in an array
- `math_change` — gravity / horizontal scroll
- `random` — new pipe gap height
- `playnote` (2) + `muteout` (1) — chirp on flap, silence after (tokybird3)
- `text_join_str_num` + `console_print` — debug
- `repeat_counter` — frame timing

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tokybird3.xml` | 299 | root, audio + NeoPixel + analog input. The "fullest" variant. |
| `xml/tokybird_sept15.xml` | 249 | Community Sept 15. Touch-input variant, no audio, no NeoPixel. |

The two files are siblings — same gameplay shape, different input/output modalities.

## MCP relevance
- Clean example of a **simple 2-D scrolling-obstacle game** drawn entirely with OLED primitives.
- Demonstrates **`screen_drawline` as scrolling pipes** — two vertical lines per pipe pair, scrolled by decrementing x-positions stored in `static_array`.
- Demonstrates **`playnote` + `muteout`** for short feedback chirps. Important: the block-dictionary notes `muteout` emits a `outTone(pin, 0)` (firmware bug workaround) — this family uses it correctly to silence a previous `playnote`.
- Reference for **physics step + render in `main_repeat` + `timer_every`** with simple gravity (`math_change` on vy each tick) and a flap impulse on input.

## Snippet (most representative)
Pseudo-summary (translated from `tokybird3.xml`):
```text
init: place 3 pipes at x = 128, 192, 256 in static_array

main_repeat:
  if timer_every(5 ms):
    if read_input IN1 > threshold:
      vy = -3                                  # flap
      playnote(OUT5, octave=5, note=C)        # chirp on
      muteout(OUT5)                            # chirp off (next tick)
    vy += 1                                    # gravity
    bird_y += vy
    for each pipe in static_array: x -= 1; if x < 0 reset to 128 + random_gap
    if bird hits ground or pipe: game_over
  clear_screen
  for each pipe: screen_drawline(top); screen_drawline(bottom)
  screen_setcursor(bird_x, bird_y); screen_fillcircle(3)
  screen_setcursor(0,0); print_screen("Score: " + score)
  update_screen
```
