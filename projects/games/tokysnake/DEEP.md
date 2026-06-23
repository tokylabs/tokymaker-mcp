# TokySnake — Deep Dive

## 1. Overview
TokySnake is a feature-complete clone of the classic Snake arcade game built entirely in Tokymaker Blockly. The playfield is not the 8×8 matrix but three external NeoPixel strips wired in parallel on OUT1/OUT2/OUT3, addressed as a "wide" 2-D grid. The OLED is reserved for score and status text. Authored primarily by Ben (v5 line) and parallel "final for V3" builds in the Community codes folder; granada's `snake.xml` is bit-identical to Ben's latest v5.

What is clever:
- Uses **three NeoPixel strips as one grid** rather than the matrix — gives wider playfield + more vivid color.
- **Ring-buffer snake body** spread across multiple `static_array` slots (each slot holds 16 cells, so multiple arrays chained give >16 segments).
- **`main_repeat` + `timer_every`** decouples input/HUD from the snake step, so the game doesn't feel sluggish.

## 2. Architecture
```
+------------------------------------------------------------+
| main_repeat (50 ms)                                        |
|   - istouchclicked(TP1) ? reset                            |
|   - read_input IN1/IN2/IN5 -> direction                    |
|   - if (timer_every 10 ms)                                 |
|       advance_snake_one_step()  // updates body[] + score  |
|   - render_strips()             // clrserialrgb + paint    |
|   - render_hud()                // OLED text + circle      |
+------------------------------------------------------------+
```

Global state lives in Blockly variables and the global static arrays (A..G, X, Y, Z). Variables observed across files: snake head x/y, direction, score, food x/y, body length, tick counter (`repeat_counter`), random seeds.

## 3. Block-by-block walkthrough

### Setup (top-of-file `variables_set` chain)
Sets initial head position, direction, body length=1, and seeds the body coordinates with `static_array_set`. No `wifi_set` / `iotplatform_login` in this family (see `tokysnake-iot` for that variant).

### Input section
- `read_input` IN1, IN2, IN5 (returns 0–100). Compared against thresholds via `logic_compare` and combined with `logic_operation` to pick one of four directions.
- `istouchclicked` on TP1=12 — resets the snake to initial state (clearing body, re-seeding food).

### Game-state step (inside `timer_every` 10 ms)
- `math_change` increments head_x/head_y by ±1 depending on direction variable.
- Cascade of `controls_if` / `logic_compare` for collision tests (bounds, body hit, food hit).
- On food: `random` chooses new food cell; length++; score++ via `math_change`.
- On collision: a "game over" branch triggers `outservo` (servo wiggle on OUT5/pin 27) and an `output` PWM kick.
- Body ring buffer: `static_array_set` overwrites the oldest slot with the new head; the tail is implicit (the loop walks only `length` cells from the tail index).

### Render — NeoPixels
- `clrserialrgb(23)`, `clrserialrgb(26)`, `clrserialrgb(25)` clear the three strips each frame.
- `controls_repeat_ext` walks the body indices; for each, `setserialrgb(strip_pin, index, r, g, b)` paints one cell. Which strip is chosen by y-band.
- `setserialrgb(18, 1, …)` lights the on-head NeoPixel as a heartbeat / status indicator.

### Render — OLED
- `screen_setcursor(x,y)` + `screen_settextsize(2)` + `print_screen("Score: "+score)` + `screen_drawcircle(r)` for decoration + `update_screen()` to flush. About 8 `screen_drawcircle` calls per frame draw the score/icon frame.

## 4. Hardware wiring
- **OUT1 (pin 23)** — NeoPixel strip A
- **OUT2 (pin 26)** — NeoPixel strip B
- **OUT3 (pin 25)** — NeoPixel strip C
- **OUT4 (pin 5) / OUT5 (pin 27)** — game-over actuator (one `outservo` + one `output`); the `output_number=5` field maps to OUT4, and pin 27 is OUT5
- **On-head NeoPixel (pin 18)** — single LED, status
- **IN1 (34), IN2 (33), IN5 (39)** — analog direction inputs
- **TP1 (12)** — capacitive touch reset
- **OLED** — I2C 0x3D, auto-attached by any `screen_*` block

No sonar/Pixy, so the head port is free.

## 5. Patterns demonstrated
- **NeoPixel-strip-grid**: three parallel strips on consecutive OUT pins, addressed by precomputed `index` (1..N) from logical (x, y).
- **Ring-buffer in `static_array`**: head writes to `(tail+length) mod 16`; tail advances on move; length+1 on food.
- **Cooperative scheduling**: `main_repeat` (50 ms outer) + `timer_every(10 ms)` (inner step) keeps input responsive while the snake animates at a fixed rate.
- **Random food placement loop**: `random(0, N)` re-rolled inside an `if hits body` to avoid spawning on the snake.
- **OLED HUD on top of LED gameplay**: text + decorative `screen_drawcircle` calls grouped before a single `update_screen`.

## 6. Gotchas / version notes
- All 7 files are structurally near-identical. Block-count progression 2527 → 2552 → 2556 → 2565 → 2566 reflects incremental cosmetic additions, not architectural changes.
- `tokysnake_final_forv3.xml` (2527) and `…_sept20.xml` (2527) have identical block counts but different MD5s — likely whitespace/ordering only.
- granada's `snake.xml` (2566) is conceptually a fork/copy of Ben's `tokysnake_v5_20220429.xml` (same 2566 block count, same top frequencies). Treat them as equivalent for learning.
- This family does **not** call `iotplatform_*` — for IoT score posting see the `tokysnake-iot` sibling family.
- `outservo` on OUT5 (pin 27): if a user later adds a `dotdrv_init` block, OUT5 will be repurposed and the game-over actuator will break.

## 7. MCP authoring guidance
- **Safe to vary**: snake speed (change `timer_every` period); colors (the R/G/B literals inside `setserialrgb`); score thresholds; reset button (swap TP1 for `isbuttonclicked` A/B).
- **Safe to swap**: the 3-strip grid can be reduced to one strip if the playfield is narrowed; just rewrite the `strip_for_y` lookup.
- **Risky to change**: the body-ring-buffer indexing — the program assumes 16 slots per array. Going larger requires chaining a second `static_array` letter.
- **What breaks**: replacing `timer_every` with raw `delayms` would freeze input; do not do this.
- **For score-IoT remix**: see `tokysnake-iot/DEEP.md` — the IoT variant adds `wifi_set`, `iotplatform_login`, and an `iotplatform_publish` of the final score on game-over.

## 8. Variants in this family
| File | Date/version | Distinct from siblings | Status |
|---|---|---|---|
| `tokysnake_v5_20220429.xml` | Ben v5 (Apr 29 2022) | Latest, 2566 blocks | Working |
| `snake.xml` | granada (no date) | Bit-equivalent fingerprint to v5_20220429 | Working |
| `tokysnake_v5_20220425.xml` | Ben v5 (Apr 25 2022) | 1-block diff vs Apr 29 | Working |
| `tokysnake_final_forv3_sept25.xml` | Community Sept 25 | +cosmetic over Sept 21 | Working |
| `tokysnake_final_forv3_sept21.xml` | Community Sept 21 | +cosmetic over Sept 20 | Working |
| `tokysnake_final_forv3.xml` | Community (undated) | 2527 blocks, base of "final" line | Working |
| `tokysnake_final_forv3_sept20.xml` | Community Sept 20 | 2527 blocks, MD5 differs from undated | Working |

## 9. Representative XML snippet
Snake body cell render (transcribed pattern from the v5 file — body coordinate `i` read from a static array, mapped to one of three strips):
```xml
<block type="controls_repeat_ext">
  <value name="TIMES">
    <block type="variables_get"><field name="VAR">length</field></block>
  </value>
  <statement name="DO">
    <block type="variables_set"><field name="VAR">cell</field>
      <value name="VALUE">
        <block type="static_array_get">
          <field name="VAR">0</field>     <!-- array A: body x -->
          <value name="index">
            <block type="variables_get"><field name="VAR">i</field></block>
          </value>
        </block>
      </value>
      <next>
        <block type="setserialrgb">
          <field name="pin">23</field>    <!-- OUT1 strip -->
          <value name="index"><block type="variables_get"><field name="VAR">cell</field></block></value>
          <value name="red"><block type="math_number"><field name="NUM">0</field></block></value>
          <value name="green"><block type="math_number"><field name="NUM">80</field></block></value>
          <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
        </block>
      </next>
    </block>
  </statement>
</block>
```
The same pattern repeats for pin 26 and pin 25 (the other two strips), with the strip choice driven by a `controls_if` over the cell's y-band.
