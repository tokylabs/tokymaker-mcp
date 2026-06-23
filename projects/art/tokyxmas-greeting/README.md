# TokyXmas Greeting
**Topic:** art-decoration · **Secondary:** display-matrix-led, audio-music · **Complexity:** complex · **Author(s):** Ben, root · **Files:** 2

## Objective
Holiday greeting card on the Tokymaker: a Christmas-themed animation on the OLED + matrix + NeoPixel, accompanied by a melody played on the buzzer. Two files: Ben's `TokyXmasGreeting_2019` is a massive 2238-block production; `Merry Christmas` is a smaller (213-block) variant.

## Hardware required
- OLED 128x64 I2C @ 0x3D — primary visual.
- 8x8 LED matrix (`static_array`-driven sprites) — supplementary visuals.
- NeoPixel (on-head pin 18 and/or strip) — accent lighting / blinking tree lights.
- Buzzer — plays the carol via `playnote` / `playtone`.
- Analog inputs / buttons — UI navigation between scenes (in `TokyXmasGreeting_2019`).

## Key blocks used
- Audio: `playnote(pitch, duration)`, `playtone(freq, duration)`.
- Matrix: implicit (`static_array_get`/`set` + `setserialrgb` for NeoPixel accents).
- OLED: `screen_drawPixel`, `screen_drawline`, `screen_drawcircle`, `screen_fillcircle`, `screen_setcursor`, `screen_settextsize`, `clear_screen`, `print_screen`, `update_screen`.
- NeoPixel: `setserialrgb` (+ `updateserialrgb` implicit / sticky).
- `read_input`, `static_array_get`/`set`, `clear_screen`.

## Files in this family
| File | Blocks | Author | Notes |
|------|--------|--------|-------|
| `xml/tokyxmasgreeting_2019.xml` | 2238 | Ben | Largest in the entire batch — full production with music, sprites, scenes |
| `xml/merry-christmas.xml` | 213 | root | Compact Merry Christmas card |

## MCP relevance
Demonstrates **multi-modal coordinated animation**: OLED graphics, accent NeoPixel, melody on buzzer, and possibly matrix sprites all driven from one program. The 2238-block size is dominated by:
- Note-list of the carol (one `playnote` per note × many notes).
- Sprite tables in `static_array` for the OLED illustrations and matrix patterns.
- Per-scene draw routines (one per "page" of the card).

Patterns:
- **Audio time as master clock** — the song's notes define the animation rhythm; visuals change between bars.
- **Audio + visual interleaving** — `playnote(...)` blocks for a duration; in parallel (between notes or via `timer_every`), update the OLED.
- **Sprite table + scene index** — same `static_array` pattern as `matrix-led-art`, applied to OLED bitmaps as well.
- **Greeting-card pacing** — `delayms` and scene transitions, similar to `splash` but longer and richer.

## Snippet (concept)
```
# play one phrase of carol while showing scene 1
playnote(C5, quarter); update_oled_scene1_frame_a; setserialrgb tree-lights
playnote(D5, quarter); update_oled_scene1_frame_b
playnote(E5, half);    update_oled_scene1_frame_c
# transition
clear_screen; draw_scene2; ...
```

See `DEEP.md` for the audio-visual coordination, note-table size, scene structure, and the constraint that `playnote` is blocking.
