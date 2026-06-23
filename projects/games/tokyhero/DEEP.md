# TokyHero — Deep Dive

## 1. Overview
TokyHero is an iterative-development series — 9 files by `root` that span a single design idea (a Guitar-Hero-style "scrolling note highway" on a NeoPixel strip) from a 28-block prototype up to two ~1170-block mature variants. Six of the files are explicitly tagged `OK` (working) by the author; three are tagged `no_OK` (not working / in-progress). For MCP authoring this family is most valuable as a **complexity-ladder reference** — the same gameplay implemented at 28, 54, 83, 116, 136, 204, 256, 1170, and 1192 blocks.

What's clever:
- **NeoPixel strip = scrolling 1-D playfield**, indices 1..N animated by per-tick shifts.
- **Static colour map** — a `static_array` table maps row index → RGB triple, so a single per-cell `setserialrgb` is data-driven.
- **`repeat_counter` heavy usage** (208× in the mature files) — used both as the per-LED loop variable and as the time-base for the scrolling effect.

## 2. Architecture (mature variant: `tokyhero_map_colours_ok.xml`)
```
+------------------------------------------------------------+
| init (top-of-file): static_array_set 64 entries of colours |
+------------------------------------------------------------+
| main_repeat (50 ms)                                        |
|   - if timer_every(100 ms):                                |
|       shift_highway_down_one()  // 64 setserialrgb calls   |
|       inject new note at LED[1]                            |
|   - if read_input IN1 > threshold: judge_press()           |
+------------------------------------------------------------+
```

The smaller variants either drop the colour-map (`tokyhero_mod_LED_OK.xml`), drop the scrolling timer (`tokyhero_map_no_OK.xml`), or drop the array-based note table entirely (`tokyhero5.xml`).

## 3. Block-by-block walkthrough

### Mature: `tokyhero_map_colours_ok.xml` (1170 blocks)
- **64 `setserialrgb` calls** — every LED is addressed explicitly (no `controls_repeat_ext` over the strip; the author unrolled the loop).
- **`static_array_set` × 20, `static_array_get` × 20** — colour/note tables, indexed by position.
- **`math_map` × 64** — converts internal note value into per-LED `red`/`green`/`blue` channel values.
- **`logic_compare` × 156, `logic_operation` × 64** — the giant conditional cascade that decides per-LED colour each tick.
- **`controls_if` × 45** — branching for note type / power-up / empty.
- **1 `timer_every`** — the per-frame shift clock (period=100 ms, see field).
- **1 `read_input`** — IN1 = press detector.
- **1 `text_join_str_num` + 1 `print_screen` + 1 `update_screen` + 1 `clear_screen`** — minimal OLED HUD (probably score).
- **0 procedures** — entirely flat code (the 208 `repeat_counter` references are not loop bodies but value reads scattered across the cascade).

### Prototype: `tokyhero5.xml` (28 blocks)
- One `main_repeat`. Inside:
  - `istouchpressing(TP1)` and `istouchclicked(TP1)` — press detection (2 different blocks).
  - `screen_setcursor` + `screen_fillcircle(5)` + `update_screen` — draws a ball on the OLED.
  - `math_change` — moves the ball.
  - A small `controls_repeat_ext` controlled by a `time1` variable for sustained press detection.
- No NeoPixels, no static arrays — purely an OLED ball + touch sketch. The "scrolling highway" idea is not yet implemented.

### LED-only minimal: `tokyhero_mod_LED_OK.xml` (116 blocks)
- 5 `setserialrgb`, 4 `controls_repeat_ext`, 2 `clrserialrgb`, 2 `delayms`.
- No `read_input`, no `static_array_*`, no `timer_every`.
- Just an animated NeoPixel strip — a "demo" of the scrolling visual without the game.

## 4. Hardware wiring
- **OUT1 (pin 23)** — NeoPixel strip, addressed at indices 1..64 in mature variants
- **IN1 (pin 34)** — analog press input (or button-like via threshold)
- **TP1 (pin 12)** — touch (prototype only)
- **OLED I2C 0x3D** — only used in prototype + smallest files; the mature variants reduce OLED to a single line of score
- **No sonar, no Pixy, no IoT, no motor shield**

A user wiring this physically: NeoPixel strip of 64 LEDs on OUT1, plus one IN1 button.

## 5. Patterns demonstrated
- **NeoPixel as 1-D playfield** — strip indices animate by per-tick shift; the eye perceives motion.
- **Colour table in `static_array`** — `setserialrgb(pin, i, R, G, B)` where `R/G/B` come from `static_array_get` keyed by note-type.
- **Unrolled loops vs `controls_repeat_ext`** — the mature variant unrolls the 64-LED render into 64 explicit blocks, which inflates block count but eliminates indexing logic.
- **`timer_every` as scroll clock** — separating the scroll rate from the input poll rate.
- **Iterative learning ladder** — naming convention `_ok` / `_no_OK` documents which files actually work.

## 6. Gotchas / version notes
- **Trust the `_ok` suffix.** Three files (`tokyhero_map_color_arraylinked_no_ok`, `tokyhero_mod_plus_array_2colors_no_OK`, `tokyhero_map_no_OK`) are explicitly broken-in-progress by the author.
- **The 1192-block "biggest" file is the `no_OK` one** — block count does NOT correlate with correctness here. Prefer `tokyhero_map_colours_ok.xml` (1170) for adaptation.
- **The mature files unroll 64 LEDs** — modifying strip length requires re-emitting many `setserialrgb` blocks; consider rewriting with `controls_repeat_ext` + `setserialrgb` indexed by `repeat_counter` to make it parametric.
- **`timer_every` periods** vary: 100 ms (mature), 5 ms (smaller). Going faster than ~10 ms is wasteful here.
- **No audio.** A real Guitar-Hero clone would want `playnote` per beat — this family does not.

## 7. MCP authoring guidance
- **Want a minimal scrolling NeoPixel demo?** Start from `tokyhero_mod_LED_OK.xml` (116 blocks).
- **Want a small button-reactive ball on OLED?** Start from `tokyhero5.xml` (28 blocks).
- **Want a full "note highway" game?** Start from `tokyhero_map_colours_ok.xml` (1170 blocks). Avoid the 1192-block `no_OK` sibling.
- **Safe to vary**: scroll period (`timer_every` field), per-row colour values in the static array, threshold for press judging, strip length (if you parametrize the render).
- **Safe to swap**: IN1 for `isbuttonclicked(A)` for a true button; TP1 for IN-pin if user has analog hardware.
- **Risky**: re-rolling the unrolled `setserialrgb` cascade — easy to mis-index and corrupt the highway. Test in small chunks.
- **Don't**: add `playnote` on OUT1 — that's the NeoPixel pin. Use OUT4 or OUT5 instead for audio.

## 8. Variants in this family
| File | Date/ver | Distinct | Status |
|---|---|---|---|
| `tokyhero_map_colours_ok.xml` | mature | 1170 blocks, 64-LED scrolling highway with array-mapped colours | OK |
| `tokyhero_map_color_arraylinked_no_ok.xml` | mature | 1192 blocks, more elaborate array linkage — broken | no_OK |
| `tokyhero_mod_array_ok.xml` | mid | 256 blocks, 4 `timer_every` (highest count), array iteration | OK |
| `tokyhero_map_one_colour_ok.xml` | small | 204 blocks, single-colour scroll | OK |
| `tokyhero_mod_plus_array_2colors_no_OK.xml` | small | 136 blocks, 2-colour attempt — broken | no_OK |
| `tokyhero_mod_LED_OK.xml` | small | 116 blocks, pure LED animation, no game | OK |
| `tokyhero_mod_plus_array_OK.xml` | tiny | 83 blocks, minimal "plus array" iteration | OK |
| `tokyhero_map_no_OK.xml` | tiny | 54 blocks, 4-LED demo — broken | no_OK |
| `tokyhero5.xml` | proto | 28 blocks, OLED ball + touch — the original sketch | OK |

## 9. Representative XML snippet
A typical highway-cell render (transcribed from `tokyhero_map_colours_ok.xml`):
```xml
<block type="setserialrgb">
  <field name="pin">23</field>
  <value name="index">
    <block type="variables_get"><field name="VAR">i</field></block>
  </value>
  <value name="red">
    <block type="math_map">
      <value name="value">
        <block type="static_array_get">
          <field name="VAR">0</field>   <!-- colour-table array A -->
          <value name="index">
            <block type="variables_get"><field name="VAR">noteAtPos</field></block>
          </value>
        </block>
      </value>
      <value name="f_min"><block type="math_number"><field name="NUM">0</field></block></value>
      <value name="f_max"><block type="math_number"><field name="NUM">7</field></block></value>
      <value name="t_min"><block type="math_number"><field name="NUM">0</field></block></value>
      <value name="t_max"><block type="math_number"><field name="NUM">100</field></block></value>
    </block>
  </value>
  <value name="green">...</value>
  <value name="blue">...</value>
</block>
```
The press judge:
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_compare">
      <field name="OP">GT</field>
      <value name="A">
        <block type="read_input"><field name="input_number">34</field></block>
      </value>
      <value name="B">
        <block type="math_number"><field name="NUM">50</field></block>
      </value>
    </block>
  </value>
  <statement name="DO0">
    <!-- judge: compare static_array_get(notes, head) to expected note -->
  </statement>
</block>
```
