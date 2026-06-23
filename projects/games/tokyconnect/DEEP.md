# TokyConnect — Deep Dive

## 1. Overview
Two turn-based "drop a disc, get N in a row" board games rendered on the OLED. Ben's Connect-5 (`tokyconnect5_v5_2019june9d_finalbuild_4.2.xml`, 3541 blocks) is the larger, procedurally-decomposed variant; Community's Connect-4 (`tokyconnect4_jan27-(1).xml`, 3151 blocks) is more hardware-rich (touch, NeoPixels, actuator) but procedure-light. Together they show two valid styles for the same gameplay shape.

What's clever:
- **Board fits entirely on the 128×64 OLED** as a grid of circles drawn by `screen_drawcircle` / `screen_fillcircle`.
- **Win detection as 4 directional procedures** in Connect-5 — clean separation of horizontal / vertical / two-diagonal checks.
- **Analog column selector** — IN1 (0..100) mapped via thresholds to a column index. Smooth, fast, no buttons needed for picking.

## 2. Architecture (Connect-5)
```
+------------------------------------------------------------+
| main_repeat (50 ms)                                        |
|   - col = thresholded(read_input IN1)                      |
|   - call drawBoard()           // per-cell screen_drawcircle|
|   - call drawCursor(col)        // screen_fillcircle preview|
|   - if commitButton():                                     |
|       call dropDisc(col)                                   |
|       if call checkWin(player): call winAnimation(); reset |
|       player = swap()                                      |
|   - call updateHud()            // print_screen score/turn |
|   - if timer_every(1 ms): tick blink counter               |
+------------------------------------------------------------+
| 8 procedures: drawBoard, drawCursor, dropDisc, checkHoriz, |
|               checkVert, checkDiagLR, checkDiagRL, winAnim |
+------------------------------------------------------------+
```

Connect-4 is similar but with all logic inlined inside `main_repeat` (no procedures), driven by `istouchclicked(TP1)` for commit and `output(23, p)` for haptic.

## 3. Block-by-block walkthrough

### Setup
Initial `variables_set` cascade defines: current player (1/2), board dimensions, board origin (x, y on OLED), cell radius, score counters. `static_array_set` pre-fills the board with 0 (empty).

### Input
- `read_input` IN1=34 → mapped to column index by a chain of `logic_compare` + `logic_operation`.
- Commit:
  - **Connect-4**: `istouchclicked(TP1=12)` (2 calls — likely one for commit, one for reset).
  - **Connect-5**: no `istouch*` block found — likely also IN1 or a held-input pattern; commit may be triggered by repeated frames in the same column (long-press semantics) or by a Blockly comparator the count summary obscures.

### Drop logic
- Iterate row from bottom to top of `col`, find first `static_array_get(board, row*W+col)==0`.
- `static_array_set(board, row*W+col, currentPlayer)`.
- In Connect-4: `output(23, 60); delay; output(23, 0)` for haptic feedback.

### Win check (Connect-5 procedures)
- `checkHorizontal()`: scans rows, counts consecutive same-player; returns "win" via a global variable.
- `checkVertical()`: similar for columns.
- `checkDiagLR()`, `checkDiagRL()`: the two diagonals.
- Master `checkWin(player)` calls all four; sets `winner` variable.

### Render
- **OLED** (full canvas):
  - `clear_screen` once per frame; `screen_setcursor(cellX, cellY)` for each cell; `screen_drawcircle(r)` for empty, `screen_fillcircle(r)` for occupied; colour differentiation per player by radius or by drawing inner+outer circles.
  - HUD: `screen_setcursor`, `screen_settextsize`, `print_screen("P1: " + score1)` etc.
  - `update_screen()` once per frame.
- **NeoPixel** (Connect-4): 15 `setserialrgb` on OUT1=23 — likely a status bar (winning highlight).
- **NeoPixel** (Connect-5): 1 `setserialrgb` + 1 `clrserialrgb` — minimal, status pixel only.

## 4. Hardware wiring
- **OLED I2C 0x3D** — primary board renderer
- **IN1 (pin 34)** — analog column selector
- **TP1 (pin 12)** — touch commit (Connect-4 only)
- **OUT1 (pin 23)** — NeoPixel strip + (Connect-4) haptic `output`
- **On-head NeoPixel (pin 18)** — referenced by `setserialrgb` for status / winner
- **No sonar, no Pixy, no IoT, no motor shield**

`output` on OUT1 in Connect-4 conflicts with NeoPixel usage of the same pin — but the program sequences them: NeoPixel writes during idle, PWM `output` only during the drop-haptic moment. An LLM remixing this should be aware that mixing modes on a single pin is fragile.

## 5. Patterns demonstrated
- **OLED grid renderer** via `screen_drawcircle` per cell — applicable to any board game (chess, checkers, sudoku).
- **Board state in `static_array`s** — row-major packing across multiple arrays for boards >16 cells.
- **Directional win check as 4 procedures** — clean, reusable for any N-in-a-row variant.
- **Analog-as-selector** — `read_input` thresholded to a small integer range (1..N) without `math_map`.
- **Heavy `console_print` diagnostics** (Connect-5) — 267 calls for tracing game state.

## 6. Gotchas / version notes
- **Two different rule variants** (Connect-4 vs Connect-5) — not interchangeable. The win-check loops have hard-coded "4" or "5" thresholds.
- **OUT1 dual-use** in Connect-4 (NeoPixel + `output` PWM) — works because they're temporally separated, but a careless remix that adds `setserialrgb` inside the drop-haptic window would scramble the strip.
- **Connect-5 has no `istouch*` blocks** — commit mechanism is more subtle (probably long-press / debounce in the analog reading). An LLM should not assume a touch commit when adapting this file.
- **`timer_every(1ms)`** in both files: useful for blinking but very high-frequency — consumes a timer slot each. Keep an eye on the 12-timer cap when extending.
- **Connect-4 file name** contains `(1)(1)` and `(2021_02_27 19_30_50 UTC)` — the manifest already dropped one near-duplicate.
- **`muteout`/`playnote`** are not used — no audio.

## 7. MCP authoring guidance
- **Safe to vary**: win threshold (4 → 5 → N), board dimensions (resize the static arrays + adjust render origin), player colours, commit input.
- **Safe to swap**: `screen_drawcircle` for `screen_fillcircle` to change disc style; replace haptic `output` with `playnote` / `playtone` for audio feedback.
- **Risky**: increasing board size beyond what fits the OLED at the current cell radius; or removing the win-check procedures (Connect-5) without adapting their global-variable side effects.
- **Don't**: combine the haptic `output` on OUT1 with simultaneous `setserialrgb(23, …)` writes — the strip will glitch.

## 8. Variants in this family
| File | Author | Distinct | Status |
|---|---|---|---|
| `tokyconnect5_v5_2019june9d_finalbuild_4.2.xml` | Ben | Connect-5, procedural (8 procs), 267 console_print, 1 NeoPixel | Working |
| `tokyconnect4_jan27-(1).xml` | Community | Connect-4, no procedures, 2 touch, 3 actuator outputs, 15 NeoPixel | Working |

## 9. Representative XML snippet
The OLED board renderer per-cell (transcribed shape):
```xml
<block type="controls_repeat_ext">
  <value name="TIMES">
    <block type="variables_get"><field name="VAR">boardHeight</field></block>
  </value>
  <statement name="DO">
    <block type="controls_repeat_ext">
      <value name="TIMES">
        <block type="variables_get"><field name="VAR">boardWidth</field></block>
      </value>
      <statement name="DO">
        <block type="screen_setcursor">
          <value name="x">
            <block type="math_arithmetic">
              <field name="OP">ADD</field>
              <value name="A"><block type="variables_get"><field name="VAR">originX</field></block></value>
              <value name="B">
                <block type="math_arithmetic">
                  <field name="OP">MULTIPLY</field>
                  <value name="A"><block type="variables_get"><field name="VAR">col</field></block></value>
                  <value name="B"><block type="math_number"><field name="NUM">12</field></block></value>
                </block>
              </value>
            </block>
          </value>
          <value name="y">...</value>
          <next>
            <block type="controls_if">
              <value name="IF0">
                <block type="logic_compare">
                  <field name="OP">EQ</field>
                  <value name="A">
                    <block type="static_array_get">
                      <field name="VAR">0</field>
                      <value name="index">
                        <!-- row*W+col -->
                      </value>
                    </block>
                  </value>
                  <value name="B"><block type="math_number"><field name="NUM">0</field></block></value>
                </block>
              </value>
              <statement name="DO0">
                <block type="screen_drawcircle">
                  <value name="Radius"><block type="math_number"><field name="NUM">4</field></block></value>
                </block>
              </statement>
              <statement name="ELSE">
                <block type="screen_fillcircle">
                  <value name="Radius"><block type="math_number"><field name="NUM">4</field></block></value>
                </block>
              </statement>
            </block>
          </next>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
