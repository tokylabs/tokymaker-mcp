# TokyBird — Deep Dive

## 1. Overview
Two Flappy-Bird-style implementations on the Tokymaker. `tokybird3.xml` (root, 299 blocks) is the fuller variant with **analog flap input**, **NeoPixel status pixel**, and **audio chirp** (`playnote` + `muteout`). `tokybird_sept15.xml` (Community, 249 blocks) is a quieter touch-button variant — same gameplay shape but no audio, no NeoPixel.

What's clever:
- **All graphics with primitives** — bird is `screen_fillcircle(3)`, pipes are pairs of `screen_drawline` calls, ground/ceiling are also lines. No matrix, no sprites.
- **Pipe x-positions in `static_array`** — 3 pipes recycled (when one scrolls off-screen its x is reset to 128 + a random offset).
- **Audio with `playnote` + `muteout` for one-shot chirps** — exactly the canonical way to produce a brief note without a `delayms` in between.

## 2. Architecture (`tokybird3.xml`)
```
+------------------------------------------------------------+
| init: pipe[0..2].x = 128, 192, 256 (static_array_set)      |
|       pipe[0..2].gapY = random                             |
+------------------------------------------------------------+
| main_repeat (50 ms)                                        |
|   - if timer_every(5 ms):                                  |
|       if read_input(IN1) > threshold:                      |
|           vy = -3                                          |
|           playnote(OUT5, 5, C)                             |
|           muteout(OUT5)         // chirp duration ≈ 1 tick |
|       vy += gravity                                        |
|       bird_y += vy                                         |
|       for p in pipes: p.x -= 1; if p.x < 0: p.x = 128 + r  |
|       collision_check()                                    |
|   - clear_screen                                           |
|   - for each pipe: 2× screen_drawline (top & bottom)       |
|   - screen_setcursor(bird_x, bird_y); screen_fillcircle(3) |
|   - screen_setcursor(0,0); print_screen("Score: " + score) |
|   - update_screen                                          |
+------------------------------------------------------------+
```

## 3. Block-by-block walkthrough

### Setup
- `variables_set` cascade for bird_x (fixed), bird_y, vy, score.
- 3× `static_array_set` to seed pipe x-positions, plus 1 more for the gap-y array — total 4 sets per file.
- 1× `setserialrgb(pin=23)` for the on-strip status pixel (tokybird3 only).
- 1× `clrserialrgb` to start with the strip clean.

### Input
- **tokybird3**: 4× `read_input(IN1=34)` — likely read for flap, plus reads for score/menu logic. Compared `> threshold` to a `math_number`.
- **tokybird_sept15**: 1× `istouchclicked(TP1=12)` — single touch press = flap.

### Physics (inside `timer_every(5 ms)`)
- 19 `static_array_get` and 4 `static_array_set` — read pipe x's and gap-y's, update on recycle.
- `math_change` to apply gravity to vy and update bird_y.
- 6 `screen_drawline` per frame: two per pipe × 3 pipes.
- `random` × 3 for pipe gap y when recycling.

### Audio (tokybird3 only)
- `playnote(OUT5=27, octave=5, note=C)` on flap. Note: octave=5, the field uses octave 1..8 mapped to 0..7 in the generator.
- `muteout(OUT5)` immediately after — sets `outTone(27, 0)` which silences the tone. The chirp duration is effectively the time between these two block executions, i.e. one `main_repeat` tick (~50 ms).
- This is a clean idiom for "play a brief click" on Tokymaker.

### NeoPixel (tokybird3 only)
- 1× `setserialrgb` — single status pixel on OUT1=23 indicating game state (alive vs. game-over).

### Score & HUD
- 3× `text_join_str_num` for "Score: " + score formatting.
- 3× `console_print` for serial diagnostic.
- 3× `screen_setcursor` + `print_screen` + `update_screen`.

## 4. Hardware wiring
- **OLED I2C 0x3D** — bird + pipes + score
- **OUT1 (pin 23)** — NeoPixel status pixel (tokybird3 only; 1 LED)
- **OUT5 (pin 27)** — piezo / speaker for `playnote` + `muteout` (tokybird3 only)
- **IN1 (pin 34)** — analog flap input (tokybird3)
- **TP1 (pin 12)** — touch flap (tokybird_sept15)
- **No sonar, no Pixy, no IoT, no motor shield**

In tokybird3, `setserialrgb` uses `output_number=27` field for one block — possibly the audio pin is briefly addressed as a NeoPixel pin? Looking at the field counts: `output_number=27 ×2` (the playnote/muteout pair), `pin=27 ×1` (a `setserialrgb`?). This is unusual — the user might have wired a single pixel to OUT5 alongside the piezo, but firmware-wise pin 27 cannot drive both `outTone` and `addSerialRgb` simultaneously. Treat as a probable author quirk; an LLM remixing should split audio onto OUT5 and NeoPixel onto OUT1.

## 5. Patterns demonstrated
- **OLED-only side-scroller** with `screen_drawline` for obstacles.
- **Object pool of N obstacles** stored in a `static_array`, recycled when they scroll off-screen.
- **`playnote` + `muteout` for short clicks** — duration = time between the two blocks (~ one tick).
- **Gravity + impulse** via `math_change` on a `vy` variable, reset on input.
- **`timer_every` for physics + main_repeat for render** — physics decoupled from frame rate (5 ms physics tick vs 50 ms render).

## 6. Gotchas / version notes
- **`muteout` firmware quirk**: per the block-dictionary, `muteout` is implemented as `outTone(pin, 0)`. It does *silence* the speaker, but tone-0 is itself a firmware-documented workaround for an existing bug. Works in practice; just be aware.
- **Pin 27 dual-use** in tokybird3: NeoPixel `setserialrgb` AND `playnote`/`muteout` on the same pin. This is technically a conflict — the firmware will whichever it sees last in setup. Probably the user accepts that the single pixel doesn't actually light, or they re-wired. An LLM should not reproduce this — split onto OUT1 and OUT5.
- **`random` is `randomInt(low, high)`** — `random` block in this family uses `low=0` or `low=1` consistently.
- **No countdown / start screen** — game starts immediately at `main_repeat` entry. The author wraps reset logic with an `istouchclicked` to restart.
- **5 ms `timer_every`** is aggressive — pipe scroll feels smooth but burns CPU.

## 7. MCP authoring guidance
- **Safe to vary**: pipe speed (`p.x -= N`), gap size (the random range), bird size (`screen_fillcircle` radius), gravity (the `math_change` delta).
- **Safe to swap**: input — `read_input(IN1)` for `isbuttonclicked(A=0)` if the user has a real button; or `istouchclicked` for any TP pad.
- **Safe to add**: more pipes (extend the static_array seed); a high-score IoT publish (see `tokysnake-iot` for the pattern).
- **Risky**: putting NeoPixel and audio on the same pin (the existing `tokybird3` does this but it's probably a bug).
- **Don't**: replace `playnote` + `muteout` with `playnote` + `delayms` — the `delayms` will freeze the game.

## 8. Variants in this family
| File | Author | Distinct | Status |
|---|---|---|---|
| `tokybird3.xml` | root | 299 blocks, analog input, audio chirp, NeoPixel pixel | Working |
| `tokybird_sept15.xml` | Community | 249 blocks, touch input, no audio, no NeoPixel | Working |

## 9. Representative XML snippet
The flap-chirp idiom (transcribed shape from `tokybird3.xml`):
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
    <block type="variables_set">
      <field name="VAR">vy</field>
      <value name="VALUE"><block type="math_number"><field name="NUM">-3</field></block></value>
      <next>
        <block type="playnote">
          <field name="output_number">27</field>
          <field name="octave">5</field>
          <field name="note">C</field>
          <next>
            <block type="muteout">
              <field name="output_number">27</field>
            </block>
          </next>
        </block>
      </next>
    </block>
  </statement>
</block>
```
The pipe render:
```xml
<block type="screen_setcursor">
  <value name="x"><block type="static_array_get"><field name="VAR">0</field>... pipe.x ...</block></value>
  <value name="y"><block type="math_number"><field name="NUM">0</field></block></value>
  <next>
    <block type="screen_drawline">
      <value name="nextX">...same x...</value>
      <value name="nextY">...pipe.gapY - GAP_HALF...</value>
    </block>
    <!-- second screen_drawline for the bottom half of the pipe -->
  </next>
</block>
```
