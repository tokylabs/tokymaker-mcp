# Matrix LED Art — Deep Dive

## 1. Overview
Thirteen programs spanning four authors (Ben, Community codes, root, tracy) that all paint the global 8x8 LED matrix. The biggest pieces (tracy's `logo.xml`, 1232 blocks; `matrix_v3_drawings.xml`, 360 blocks; Ben's `tokymodules_lightled8x8_4.2`, 188 blocks) are full sprite/multi-frame players with on-OLED UI. The smaller programs are minimal teaching examples (single hearts, single sprites, accelerometer demos). The family is the canonical reference for the **sprite-table pattern** on the Tokymaker.

## 2. Visual model
- 8x8 matrix, addressed as `(x, y)` with x in 0..7, y in 0..7. Origin convention is the firmware's default (consult `block-dictionary.md` for orientation).
- A frame = 64 binary cells (on/off). Multiple frames are stacked in a single `static_array` of length 64*N, indexed by `frame*64 + y*8 + x`.
- Sprite playback iterates the active frame and writes each cell with `matrix_set_one`. Animation = advance frame index every M ms.
- Accent NeoPixel(s) — on-head pin 18 and optionally a strip — animate in parallel, often colour-modulated by the same frame index.

## 3. Architecture
Two routing options coexist in this family:

**Direct matrix routing.** `matrix_set_one(x, y, v)` directly addresses the LED matrix. Used by `matrix_heart`, `ilovelux`, `acelerometro-matriz`, `matrix.xml`, `matrix_tests`, `matrix-led-image`, `logo`, `matrix_v3_drawings`, `tokymodules_lightled8x8_4.2`, `ben_led_matrix_map_test`, `led_test2`, `decoracion-i-love-toky-matrix-led`.

**OLED-rendered matrix.** `matrix-screen-heart` draws the heart on the OLED's pixel buffer via `screen_drawPixel`/`screen_fillcircle`/`screen_drawline`, then `print_screen` → `update_screen`. This is independent of the 8x8 matrix and gives 128x64 pixel-level art; the Tokymaker firmware also offers `draw_matrix8` to *render the 8x8 matrix into a corner of the OLED* — that is the bridge that lets every "matrix" program also be visible on the OLED when the physical 8x8 hardware isn't connected.

Render loop (typical):
```
main_repeat:
  if frame_timer elapsed:
    frame_index = (frame_index + 1) mod frame_count
  for y in 0..7:
    for x in 0..7:
      v = static_array_get(sprite, frame_index*64 + y*8 + x)
      matrix_set_one(x, y, v)
  optionally drive accent NeoPixel (setserialrgb + updateserialrgb)
```

## 4. Block-by-block walkthrough — canonical sprite playback (`matrix_heart`, `ilovelux`)
- **Variable setup**: `frame_index`, `frame_count`, `frame_timer`.
- **Static array init**: 64 entries authored visually, often as eight sequences of eight literal `static_array_set` calls. The author lays out the array like an 8x8 grid in the workspace.
- **Render**: nested `controls_repeat_ext` over y then x, with `matrix_set_one(x, y, static_array_get(sprite, y*8 + x))`.
- **Frame advance**: `if frame_timer > period: frame_index++; reset frame_timer`.
- **Accent**: `setserialrgb(0, r, g, b)` for the on-head pixel (pin 18), where r/g/b is derived from `frame_index` (e.g. red on, off, off cycle).
- **Flush**: `updateserialrgb` after every NeoPixel write.

### Multi-frame animated logos (`logo.xml`, `matrix_v3_drawings.xml`)
The 1232-block `logo.xml` is essentially the above with `frame_count` ≈ 12-20 frames stored sequentially in one big `static_array`. The frame data dominates the block count (every `static_array_set` is its own block). `matrix_v3_drawings.xml` adds a drawing-mode where the user can paint the 8x8 with buttons + `matrix_set_one`, then save to the array.

### Direct-coord drawing (`matrix-screen-heart`)
No `static_array`. Instead, a procedure draws a heart shape with hand-coded `screen_drawPixel` / `screen_fillcircle` calls and a `screen_println` label, then `print_screen` + `update_screen`.

### Sensor-driven (`acelerometro-matriz`)
- Read `read_input(analog)` for x and y axes of the accelerometer.
- `math_map` from raw axis range to 0..7.
- `matrix_set_all(0)` clears the previous dot.
- `matrix_set_one(mapped_x, mapped_y, 1)` lights the new dot.
- Result: a "rolling ball" on the matrix.

## 5. Hardware wiring
- 8x8 matrix is a Tokymaker peripheral; the firmware drives it from `matrix_set_*`. When physical matrix hardware is absent, `draw_matrix8` mirrors the matrix state to the OLED at 0x3D for development.
- On-head NeoPixel is on **pin 18** (Tokymaker reserved). `setserialrgb` with the right strip configuration writes to it.
- Optional NeoPixel strip on any NeoPixel-configured OUT.
- Accelerometer is internal (read via analog channels).

## 6. Patterns demonstrated
- **Canonical 8x8 sprite table** via 64-element `static_array` + nested loop.
- **Multi-frame animation** by stacking N frames in one array and indexing `frame*64 + y*8 + x`.
- **Direct per-cell drawing** with hand-coded `matrix_set_one` calls (no array) — fine for small static images.
- **OLED equivalent** drawing the same shape with `screen_drawPixel`/`fillcircle` for higher resolution.
- **Matrix as bar / dot indicator** — accelerometer drives a single lit cell.
- **`matrix_set_all` for clearing** — much faster than looping 64 `matrix_set_one(_,_, 0)`.
- **`matrix_get` for state inspection** — used by game-of-life style logic in the larger programs.
- **Accent NeoPixel in parallel** — colour driven by sprite-relative state.

## 7. Gotchas
- **`matrix_set_all(0)` is essential between frames** for direct-coord drawings if you don't paint every cell. Otherwise old cells stay lit.
- **`matrix_set_one` does not flush**: there is no separate "update matrix" block — writes appear immediately (unlike `setserialrgb` which needs `updateserialrgb`).
- **Coordinate origin**: `(0,0)` is the firmware's default corner; depending on physical mounting orientation, you may need to swap x/y or invert y in your draw code. Test with a single corner pixel before authoring a full sprite.
- **`static_array` size**: 64 per frame; multi-frame arrays grow linearly. The Tokymaker has limited block memory — multi-frame animations over ~20 frames may exceed program size.
- **`updateserialrgb` stickiness still applies** to any NeoPixel writes (on-head pin 18 or accent strip): once you call it, every subsequent `setserialrgb` requires another `updateserialrgb`.
- **OLED `print_screen` vs `update_screen`**: writing pixels updates an in-memory buffer; `print_screen` and `update_screen` are needed to push to the I2C panel. Calling them every frame for the matrix programs is wasteful if you only want the matrix to animate.

## 8. MCP authoring guidance — new sprite
1. Open a 64-cell `static_array`. Fill with 0.
2. Lay out the sprite mentally as 8 rows of 8 cells; for each lit cell, `static_array_set(sprite, y*8 + x, 1)`.
3. In `main_repeat`, nested `controls_repeat_ext` over y in 0..7, x in 0..7: `matrix_set_one(x, y, static_array_get(sprite, y*8 + x))`.
4. To animate: build a second sprite; alternate with `if frame_timer > 500: frame = 1 - frame`.
5. To accent: add `clrserialrgb` / `setserialrgb(0, r, g, b)` / `updateserialrgb` after the matrix paint.

For a *colour* 8x8 (a NeoPixel matrix wired as a strip of 64), the same pattern works but each cell becomes three `static_array` entries (R, G, B) and the inner write is `setserialrgb(y*8+x, r, g, b)` (then `updateserialrgb` once at the end).

## 9. Variants table
| Variant | File | Author | Distinguishing feature |
|---------|------|--------|------------------------|
| Multi-frame logo | `logo.xml` | tracy | ~12-20 stacked frames, biggest in batch |
| Drawing/multi-sprite v3 | `matrix_v3_drawings.xml` | tracy | Authoring-mode + playback |
| Ben's LightLED module | `tokymodules_lightled8x8_4.2.xml` | Ben | NeoPixel accent + matrix |
| Matrix map test | `ben_led_matrix_map_test.xml` | Community | Validates Ben's coord map |
| Generic matrix exercise | `matrix.xml` | root | — |
| Matrix tests | `matrix_tests.xml` | root | Smoke tests for matrix blocks |
| Heart sprite (matrix) | `matrix_heart.xml` | root | Canonical small sprite |
| Heart on OLED | `matrix-screen-heart.xml` | root | Drawn via screen_* (no array) |
| I love LUX | `ilovelux.xml` | root | Rolling text |
| I love Toky | `decoracion-i-love-toky-matrix-led.xml` | root | Static decoration |
| Image from array | `matrix-led-image.xml` | Community | Minimal sprite-from-array |
| Sprite test | `led_test2.xml` | tracy | Pattern smoke test |
| Accelerometer matrix | `acelerometro-matriz.xml` | root | Tilt → lit cell |

## 10. Representative XML snippet
```xml
<block type="controls_repeat_ext">
  <value name="TIMES"><block type="math_number"><field name="NUM">8</field></block></value>
  <statement name="DO">
    <block type="controls_repeat_ext">
      <value name="TIMES"><block type="math_number"><field name="NUM">8</field></block></value>
      <statement name="DO">
        <block type="matrix_set_one">
          <value name="X"><block type="variables_get"><field name="VAR">x</field></block></value>
          <value name="Y"><block type="variables_get"><field name="VAR">y</field></block></value>
          <value name="V">
            <block type="static_array_get">
              <field name="ARRAY">sprite</field>
              <value name="INDEX"><block type="math_arithmetic"><field name="OP">ADD</field>
                <value name="A"><block type="math_arithmetic"><field name="OP">MULTIPLY</field>
                  <value name="A"><block type="variables_get"><field name="VAR">y</field></block></value>
                  <value name="B"><block type="math_number"><field name="NUM">8</field></block></value>
                </block></value>
                <value name="B"><block type="variables_get"><field name="VAR">x</field></block></value>
              </block></value>
            </block>
          </value>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
