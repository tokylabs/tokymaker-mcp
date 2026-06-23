# TokyTetris — Deep Dive

## 1. Overview
TokyTetris is the largest single-file game in this batch (3810 blocks). Three variants exist, the latest being root's Aug 29 "modified" build (3810) which adds 22 `read_input` calls and a touch button. Ben's July 25 and Aug 11 builds are the earlier line. The architecture is a **single `main_repeat`** with no `timer_every` — the falling clock comes from `repeat_counter` modulo a divisor — and **15 procedures** carry the gameplay subsystems (rotation, lock, line-clear, spawn).

What's clever:
- **Logical grid in `static_array`** — since the 8×8 matrix can't fit a Tetris board, the grid is encoded across multiple static arrays (272 `static_array_set` calls per file is consistent with a wide playfield + piece templates).
- **5-axis analog control** — IN1..IN5 give rotate, left, right, drop, and an aux signal, all via `read_input` + threshold compare.
- **Heavy `console_print` diagnostics** — 180–198 calls per file, the most in the games-A batch, an explicit logging discipline.

## 2. Architecture
```
+------------------------------------------------------------+
| setup (synthesized): startScreen(0x3D), addSerialRgb pins  |
+------------------------------------------------------------+
| main_repeat (50 ms)                                        |
|   - input: read_input IN1..IN5 (rotate, dx, drop)          |
|   - if repeat_counter % TICK_DIVISOR == 0:                 |
|       piece.y += 1                                         |
|       if collide(): lockPiece(); clearLines(); spawn()     |
|   - render_grid()  (procedure -> matrix_set_one * N)       |
|   - render_hud()   (procedure -> OLED text)                |
|   - console_print(<state>)  // diagnostic                  |
+------------------------------------------------------------+
| 15 procedures (procedures_defnoreturn):                    |
|   rotatePiece, dropPiece, lockPiece, clearLines,           |
|   spawnPiece, drawGrid, drawNextPiece, drawHud, ...        |
+------------------------------------------------------------+
```

## 3. Block-by-block walkthrough

### Setup
- Initial `variables_set` cascade defines piece x/y, rotation, score, level, grid pointers.
- `static_array_set` calls (some of the 272 total) pre-load piece templates (I, O, T, S, Z, J, L) into reserved array slots.
- 1 `clrserialrgb` and a handful of `setserialrgb` initialise the status NeoPixel.

### Input
- IN1=34 (rotate), IN2=33 (move left), IN3=32 (move right), IN4=39 (soft/hard drop), IN5=35 (aux — likely speed/level toggle).
- The Aug 29 variant adds `istouchpressing` on TP1=12 — fast-drop / hold-to-soft-drop.

### Game step
- Lives inside the `main_repeat` body, gated by `repeat_counter % N == 0` (no `timer_every`).
- On step: try `piece.y += 1`, collision-check via `static_array_get` against the grid + piece template, lock + clear if collision, spawn next from a shuffled bag (random-based, no fancy RNG).

### Procedures (15 total, 44 calls)
Typical names inferred from the structure:
- `rotatePiece(direction)` — modifies piece rotation index; collision-tests via the piece-template arrays.
- `lockPiece()` — `static_array_set` on grid cells under the piece.
- `clearLines()` — scans grid rows; `console_print("clear:", n)`.
- `spawnPiece()` — picks next tetromino; resets x/y.
- `drawGrid()` — `matrix_set_one(row, col, on)` per filled cell; uses `repeat_counter` for animation flashes.
- `drawHud()` — OLED text (`print_screen`, `screen_setcursor`, `screen_settextsize`).

### Rendering
- **Matrix**: 3 `matrix_set_one` + 1 `matrix_set_all` + 6 `matrix_get` per file. The 8×8 matrix is used as a viewport that scrolls — `matrix_get` is used inside collision and `matrix_set_one` paints the visible window.
- **OLED**: 18 `print_screen`, 21 `screen_setcursor`, 16 `screen_settextsize`, plus `screen_drawline` and `screen_drawcircle` for HUD frame; `update_screen` flushes.
- **Console**: 180–198 `console_print` calls for diagnostics — emits via `consolePrint(...)` (firmware 0xEE01 channel).

## 4. Hardware wiring
- **8×8 matrix** — firmware-managed, used as viewport
- **OLED I2C 0x3D** — full-screen HUD
- **OUT1 (pin 23)** — NeoPixel accent/status strip (small number of LEDs)
- **On-head NeoPixel (pin 18)** — status
- **IN1=34, IN2=33, IN3=32, IN4=39, IN5=35** — analog controls
- **TP1=12** — touch (Aug 29 variant only)
- **Console** — USB serial / browser console via `console_print`

No sonar/Pixy/IoT/motor-shield — head port and OUT5 free.

## 5. Patterns demonstrated
- **`repeat_counter % N` as a tick divider** — alternative to `timer_every`; keeps timer slots free.
- **`static_array` as 2-D grid** — pack rows into successive 16-slot arrays; row-major addressing.
- **Piece templates as data** — tetromino shapes stored in arrays at boot, looked up during rotation.
- **`procedures_defnoreturn` for game subsystems** — 15 cleanly named procedures, each invoked from `main_repeat`.
- **Diagnostic logging with `console_print`** — a verbose pattern useful for debugging Blockly programs that can't be stepped.

## 6. Gotchas / version notes
- **8×8 matrix is too small for true Tetris** — this program treats it as a scrolling viewport. An LLM remixing this should know the playfield is logical, not physical.
- **5 analog inputs as buttons** — `read_input` is 0..100, so the program thresholds it. If the user physically wires actual buttons to IN pins, they may want `isbuttonclicked(IN_x)` instead (cleaner semantics).
- **No `timer_every`** in any TokyTetris file — the fall rate scales with the firmware's 50 ms `delay` inside `main_repeat`. Halving the divisor doubles the fall speed.
- **Heavy `console_print`** can flood serial if the browser console is open; consider gating with a debug flag.
- **`matrix_set_all` only used once** per file — the program prefers per-cell `matrix_set_one` for the scrolling viewport.
- **July 25 build only has 1 `read_input`** — was pre-multi-axis. Do not start adaptation from it if multi-axis is needed.

## 7. MCP authoring guidance
- **Safe to vary**: tick divisor (fall speed), grid dimensions (resize the static arrays), control pins, NeoPixel color/count, HUD layout.
- **Safe to swap**: `repeat_counter % N` for `timer_every(N*50, millis)` to free the loop body and decouple speed from `delay(50)`.
- **Risky**: changing the number of static arrays used for grid storage — the spawn/lock/clear procedures index them by name (A..G).
- **Don't**: use Pixy or sonar simultaneously (no conflict here, but worth noting — both unused).
- For a user wanting a smaller Tetris-like → consider starting from the matrix-set-all sprite-table approach (see `tokypong/tokypongled_v1.0.xml`) and adapting frames into tetromino bitmaps; the full TokyTetris is heavyweight.

## 8. Variants in this family
| File | Author | Distinct | Status |
|---|---|---|---|
| `tokytetris_v5_modified_aug29_4.2.xml` | root | 3810 blocks, 22 `read_input`, +TP1 touch | Working |
| `tokytetris_v5_aug11_final_4.2.xml` | Ben | 3714 blocks, 13 `read_input`, Ben's "final" tag | Working |
| `tokytetris_v5_july25a_4.2.xml` | Ben | 3604 blocks, 1 `read_input` — early build | Working |

## 9. Representative XML snippet
The falling-tick check via `repeat_counter % N` (transcribed shape):
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_compare">
      <field name="OP">EQ</field>
      <value name="A">
        <block type="math_modulo">
          <value name="DIVIDEND">
            <block type="repeat_counter"></block>
          </value>
          <value name="DIVISOR">
            <block type="variables_get"><field name="VAR">tickDivisor</field></block>
          </value>
        </block>
      </value>
      <value name="B">
        <block type="math_number"><field name="NUM">0</field></block>
      </value>
    </block>
  </value>
  <statement name="DO0">
    <block type="procedures_callnoreturn">
      <mutation name="dropPiece"/>
    </block>
  </statement>
</block>
```
And the per-cell grid render:
```xml
<block type="controls_repeat_ext">
  <value name="TIMES">
    <block type="math_number"><field name="NUM">8</field></block>
  </value>
  <statement name="DO">
    <block type="controls_if">
      <value name="IF0">
        <block type="static_array_get">
          <field name="VAR">0</field>  <!-- grid row array -->
          <value name="index">
            <block type="variables_get"><field name="VAR">col</field></block>
          </value>
        </block>
      </value>
      <statement name="DO0">
        <block type="matrix_set_one">
          <value name="row"><block type="variables_get"><field name="VAR">vrow</field></block></value>
          <value name="col"><block type="variables_get"><field name="VAR">col</field></block></value>
          <value name="data"><block type="logic_boolean"><field name="BOOL">TRUE</field></block></value>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
