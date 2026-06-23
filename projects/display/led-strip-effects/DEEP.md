# LED Strip Effects — Deep Dive

## 1. Overview
Seven NeoPixel-strip animation programs, ranging from 37 to 249 blocks. The family captures four distinct authoring patterns: **HSV rainbow sweep**, **static gradient**, **clap/sound-triggered effect**, and **menu-driven effect player with selectable palettes**. The largest file (`lightining5.xml`, 249 blocks, by tracy) is effectively a "remote control" UI that lets the user pick among effects and tune speed/intensity at runtime via the on-board OLED and buttons.

## 2. Visual model
- The strip is a 1D LED array, length up to 256 per OUT. All effects address it as `setserialrgb(i, r, g, b)`.
- HSV-based effects (`flowing+rainbow+led`, parts of `lightining5`) treat the strip as a hue ring; rotating the hue offset over time produces a travelling rainbow.
- Static-gradient effects (`perfect_pink_young`) write each LED once with a precomputed (r,g,b) from a lerp between two anchor colours.
- Clap/sound-driven effects (`iron-man`, `equalizer`) use `read_input(sound_freq)` as the animation parameter; the strip becomes a real-time bar graph or a counter that ticks between palette banks.
- The menu-driven `lightining5` uses three parallel `static_array` palettes (one per channel) as a lookup table; the index is animated rather than the colour itself.

## 3. Architecture
All seven follow this rough loop:
```
main_repeat:
  read inputs (sound / button / analog)
  update animation state (offset, counter, palette index)
  for i in 0..N-1:
    compute (r,g,b) for LED i
    setserialrgb(i, r, g, b)
  updateserialrgb()
  optional delayms for frame pacing
```
`lightining5` adds an outer state machine: the main loop dispatches to one of N effect functions based on a `mode` variable set by `isbuttonclicked` UI handlers; the OLED redraws the menu when `mode` changes.

## 4. Block-by-block patterns

### HSV rainbow (flowing+rainbow+led)
- `variables_set hue_offset, hue_offset + speed`
- `controls_repeat_ext` over LED count
- inside: compute `hue = (hue_offset + i * spread) % 360`, convert to RGB via piecewise `controls_if` on hue sextants (or via `math_map` if simpler), `setserialrgb(i, r, g, b)`
- after loop: `updateserialrgb`

### Static gradient (perfect_pink_young)
- Once-only `controls_repeat_ext`: lerp `(r,g,b) = (1 - t)*colorA + t*colorB` where `t = i / (N-1)`.
- `updateserialrgb` once.
- No animation; the strip just sits at the gradient.

### Clap-triggered step (iron-man)
- Inside `main_repeat`: `if read_input(sound_freq) > threshold and not armed_flag` → advance `palette_index`, set `armed_flag = true`.
- `if read_input(sound_freq) < release_threshold` → clear `armed_flag`. This debouncing prevents one clap from triggering many steps.
- Repaint all LEDs from `palette[palette_index]` (e.g. alternating red/gold).
- `updateserialrgb`.

### Sound equalizer (equalizer)
- `level = map(read_input(sound_freq), 0..max, 0..N)`.
- `clrserialrgb`.
- `controls_repeat_ext i in 0..level`: `setserialrgb(i, r, g, b)` (often colour by height — green low, yellow mid, red high).
- `updateserialrgb`.

### Menu-driven (lightining5)
- OLED renders effect names with `screen_println`, `screen_setcursor`, `screen_settextsize`, then `print_screen` + `update_screen`.
- `isbuttonclicked(up/down/select)` mutates `mode` and parameter variables.
- `static_array_get(palette_R, idx)` / `palette_G` / `palette_B` build the colour for each LED in the active effect.

## 5. Hardware wiring
- NeoPixel strip data line into the OUT configured as NeoPixel in the Tokymaker firmware; +5V and GND from the board (use external 5V for >~30 LEDs).
- OLED is on the built-in I2C bus at 0x3D (no wiring needed — internal).
- The microphone analog channel is internal; `read_input(sound_freq)` returns its level.
- Buttons used by `lightining5` are the on-board buttons (no external wiring).

## 6. Patterns demonstrated
- **HSV rainbow sweep** — hue offset rotated per frame, per-LED hue derived from offset + index.
- **Lerp gradient** — once-only computation, no animation.
- **Clap-debounced state advance** — armed/disarmed flag prevents a single sound spike from registering multiple times.
- **Bar-graph level indicator** — clear all, then light up the first `level` LEDs.
- **Effect dispatcher / menu** — a top-level `mode` variable selects which effect function runs; the OLED renders the menu; buttons mutate `mode`.
- **Parallel static_array palette** — three `static_array` (R, G, B) act as a colour LUT indexed by position or by animation step.
- **Buffer-then-flush** — universal: write every LED first, call `updateserialrgb` once.

## 7. Gotchas
- **`updateserialrgb` stickiness**: after the first `updateserialrgb`, the driver remembers that you intend to manually flush. From then on, *every* `setserialrgb` is invisible until you call `updateserialrgb` again. Forgetting this is the most common bug — symptoms are "the strip won't change colour any more" or "only the first frame shows".
- **`clrserialrgb` is not the same as `setserialrgb(i, 0, 0, 0)`** in cost — `clrserialrgb` is much faster than looping. Use it whenever you want to start a frame clean (e.g. the equalizer pattern).
- **Threshold tuning for sound**: `read_input(sound_freq)` is noisy. The two-threshold (arm/disarm) pattern in `iron-man` is required for reliable clap detection — a single threshold will fire many times per clap.
- **`controls_repeat_ext` over 256**: writing 256 LEDs every frame is the upper limit; combined with HSV-to-RGB maths, frame rates can drop below 30 FPS. Lower the LED count or precompute the palette into `static_array` and just index into it.
- **`lightining5` menu redraw**: the OLED is slow (I2C). Redrawing it every frame tanks animation FPS. Only call `print_screen`/`update_screen` when `mode` or parameters change.

## 8. MCP authoring guidance
- **New palette**: replace the HSV maths with a `static_array` LUT — three parallel arrays of length 256, indexed by `hue` or by `i`. Faster and easier to art-direct.
- **New trigger source**: replace `read_input(sound_freq)` with `isbuttonclicked`, `read_input(analog)` (potentiometer), or accelerometer to drive the same effect.
- **Two strips**: this family targets one strip per program. To drive two, the firmware OUT routing must be configured for both NeoPixel outs; `setserialrgb` calls then need a strip-id parameter (in the Tokymaker dialect available — verify in `blocks.json`).
- **Audio-reactive remix**: combine the equalizer level with HSV: hue rotates always, brightness modulates by `read_input(sound_freq)`.

## 9. Variants table
| Variant | File | Distinguishing feature |
|---------|------|------------------------|
| Menu-driven multi-effect | `lightining5.xml` | OLED+buttons UI, static_array palette LUT |
| Flowing rainbow | `light-effect-strip.xml` | One-direction hue walk |
| Iron-Man clap step | `iron-man.xml` | Sound-armed palette toggle, two-colour scheme |
| Color-stepping | `led-color-effect.xml` | Fixed palette stepped each iteration |
| HSV rainbow | `flowing+rainbow+led.xml` | Pure HSV sweep, no UI |
| Sound equalizer | `equalizer.xml` | bar-graph level from microphone |
| Pink-purple gradient | `perfect_pink_young.xml` | Static lerp, no animation |

## 10. Representative XML snippet
```xml
<block type="controls_repeat_ext">
  <value name="TIMES"><block type="variables_get"><field name="VAR">total_leds</field></block></value>
  <statement name="DO">
    <block type="setserialrgb">
      <value name="LED"><block type="variables_get"><field name="VAR">i</field></block></value>
      <value name="R"><block type="static_array_get">
        <field name="ARRAY">palette_R</field>
        <value name="INDEX"><block type="variables_get"><field name="VAR">i</field></block></value>
      </block></value>
      <value name="G">…palette_G…</value>
      <value name="B">…palette_B…</value>
    </block>
  </statement>
</block>
<block type="updateserialrgb"/>
```
