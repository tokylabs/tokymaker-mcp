# TokyXmas Greeting — Deep Dive

## 1. Overview
Two Christmas-greeting programs. Ben's `TokyXmasGreeting_2019.xml` (2238 blocks) is the largest single Blockly program in this entire knowledge base; it combines a full carol melody, scene illustrations on the OLED, NeoPixel tree-light accents, and (judging from the key-block list) the 8x8 matrix as well. `Merry Christmas` (213 blocks) is a stripped-down variant — likely one scene with a short melody — showing the same patterns at a more digestible scale.

## 2. Visual model
- **OLED**: the primary "card" surface. Each scene is a static illustration (Christmas tree, presents, "Merry Christmas" text) optionally with small animated elements (twinkling stars, falling snow).
- **NeoPixel**: tree lights — a small number of LEDs blinking in colour patterns synchronised to the melody beat.
- **8x8 matrix**: secondary visual, e.g. a small ornament or heart, animated by the same scene-index variable.
- **Buzzer**: melody. The Tokymaker buzzer plays one note at a time via `playnote(pitch, duration)`.

A scene = (OLED illustration, NeoPixel colour pattern, optional matrix sprite, melody phrase).

## 3. Architecture
Top-level outline (Ben's program):
```
# Init: clear screen, init variables, init NeoPixel
clrserialrgb; updateserialrgb

# Title scene
draw_title()
play_intro_phrase()    # blocks N seconds
delayms(...)

# Scene 1
draw_scene_1()
play_verse_1()         # melody, blocks N seconds — visuals already drawn
delayms / transition
update tree lights between notes

# Scene 2 ... Scene K
# Final scene
draw_finale()
play_outro()
```

Two execution caveats:
- **`playnote` is blocking**: while a note plays, the rest of the program waits. This means visual animation between consecutive notes is limited to whatever happens *between* `playnote` calls.
- To get *real* simultaneous audio + animation, one alternative is to compose the melody as a list (`static_array` of pitches + durations) and use `timer_every` to advance through it, calling `playtone` (non-blocking, returns immediately) instead of `playnote`. The 2238-block program likely uses serial `playnote` for simplicity; smaller variants may try the timer pattern.

## 4. Block-by-block — common patterns

### Note list as static_arrays
Pitch and duration are stored in two parallel `static_array`s, indexed by note index. Playback is `controls_repeat_ext` over the note count: `playnote(static_array_get(pitches, i), static_array_get(durations, i))`. Between notes, the NeoPixel tree-light colour is updated.

### Scene draw routine
Each `draw_scene_k` is a `procedures_defnoreturn` containing:
- `clear_screen`.
- Hand-coded shape primitives forming the illustration: triangle for tree (`screen_drawline` x 3), `screen_fillcircle` for ornaments, `screen_drawPixel` for stars, `screen_println` for greeting text.
- `print_screen` + `update_screen`.

### NeoPixel tree-light pattern
- Several pixels on a small strip (e.g. 8 LEDs).
- A colour cycle: red, green, white, blue, …
- Each beat (between `playnote` calls): rotate the cycle by one position, `setserialrgb` each LED, `updateserialrgb`.

### Matrix accent
- A single 64-cell `static_array` heart/star, played continuously while the OLED scene is active.

## 5. Hardware wiring
- OLED: internal.
- Buzzer: internal (or external on the buzzer-configured OUT).
- NeoPixel: on-head pin 18 (built-in) and/or external strip on a NeoPixel OUT.
- 8x8 matrix: physical 8x8 or rendered on OLED via `draw_matrix8`.
- Buttons (Ben's version, for scene-by-scene navigation): on-board.

## 6. Patterns demonstrated
- **Multi-modal coordinated output** — OLED graphics + NeoPixel + buzzer + matrix all driven from one main flow.
- **Note-array-driven music** — pitches and durations in parallel `static_array`s.
- **Per-scene `procedures_defnoreturn`** — same decomposition as `splash`, scaled up.
- **Blocking `playnote`-driven timing** — the carol itself paces the animation; visual updates happen between notes.
- **`updateserialrgb` between every NeoPixel state change** — sticky-update mode rule applies (any `setserialrgb` after the first flush needs another flush).
- **Sprite tables for OLED and matrix** — same `static_array` idiom as `matrix-led-art`, applied to OLED bitmaps where the layout warrants.
- **Long programs via decomposition** — 2238 blocks is manageable because the top level is just a list of scene calls; complexity is hidden inside the procedures.

## 7. Gotchas
- **`playnote` blocks the entire program**. While one note plays, you can't poll inputs, animate the OLED, or update NeoPixels. If you need true concurrency, use `playtone(freq, duration)` (which may return immediately depending on the firmware) and drive the schedule from `timer_every`.
- **`updateserialrgb` stickiness**: every NeoPixel state change needs an `updateserialrgb` flush. Don't expect `setserialrgb` to be live after the first frame.
- **Buzzer pin / volume**: the Tokymaker buzzer is on a fixed pin; some variants accept a duration in ms vs note-length symbol. Check `block-dictionary.md`.
- **Program size**: 2238 blocks is near the Tokymaker upper limit; loading/saving is slow and the IDE may lag. Split into multiple programs if you want to extend Ben's.
- **`delayms` between scenes** is blocking too. Combined with `playnote`, the entire program is a synchronous sequence.
- **NeoPixel pin choice**: on-head pin 18 vs strip OUT — pick one for the "tree lights"; mixing both requires careful pin configuration.

## 8. MCP authoring guidance — new greeting card
1. **Storyboard** the card as 3-5 scenes.
2. **For each scene**: one `procedures_defnoreturn draw_scene_k`, containing OLED draw calls + `print_screen` + `update_screen`.
3. **Compose the melody** as two parallel `static_array`s (pitches, durations). Test with a single phrase first.
4. **Define NeoPixel patterns** as palette lookups by beat index.
5. **Top-level**: alternating scene-draw and melody-phrase blocks. Interleave NeoPixel updates between notes.
6. **Optional**: button-driven navigation for slow readers.

To make it *animated within a scene* (rather than static frames between melody phrases), switch from `playnote` (blocking) to a `timer_every`-driven note scheduler, and run the scene animation in the main loop.

## 9. Variants table
| Variant | File | Notes |
|---------|------|-------|
| TokyXmas Greeting 2019 | `tokyxmasgreeting_2019.xml` | Full multi-scene card with full carol, 2238 blocks |
| Merry Christmas | `merry-christmas.xml` | Compact single-scene variant, 213 blocks |

## 10. Representative XML snippet
```xml
<block type="controls_repeat_ext">
  <value name="TIMES"><block type="math_number"><field name="NUM">32</field></block></value>
  <statement name="DO">
    <block type="playnote">
      <value name="PITCH"><block type="static_array_get">
        <field name="ARRAY">pitches</field>
        <value name="INDEX"><block type="variables_get"><field name="VAR">i</field></block></value>
      </block></value>
      <value name="DURATION"><block type="static_array_get">
        <field name="ARRAY">durations</field>
        <value name="INDEX"><block type="variables_get"><field name="VAR">i</field></block></value>
      </block></value>
      <next><!-- between notes: update tree-light colour --></next>
    </block>
  </statement>
</block>
```
