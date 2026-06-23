# TokyClock — Deep Dive

## 1. Overview
TokyClock v5 ("Sept 9 Final 4.3", author **Ben**) is a 2219-block Blockly program that turns a Tokymaker into a multi-mode digital clock and timer with an 8×8 LED-matrix front panel, OLED secondary readout, NeoPixel "tick" ring, and a physical-button + touch-pad UI. It is the most structured Ben project in the corpus: five named procedures, BCD-style digit composition on the matrix, and an explicit "actual vs target" state model that drives both count-up and count-down modes.

## 2. Architecture
The codebase splits cleanly into four planes:

1. **Input plane** (`def_ReadInput`): polls `isbuttonclicked`, `istouchclicked`, and `read_input`, populating `Input_Reset_bool`, `Game_ClockMode`, `Game_ClockSetMode`, and `Game_ActStep_int/bool`.
2. **State plane** (`def_CheckLimitValues`): bounds-checks the user-editable values, wrapping seconds/minutes/hours and toggling `Clock_CountUpDown_bool` based on whether `Clock_ActualVal` is above or below `Clock_TargetVal`. `Clock_Active_bool` gates whether time advances at all (paused vs running).
3. **Render plane** (`def_CheckUpdateSlots`, `def_LightLED`, `def_CheckUpdateLED`): composes large digit glyphs by writing 64 pixels via `matrix_set_one` (the file contains 69 of these calls — one for each pixel of a single 8×8 digit panel, with the rest driven through `TempIndex` loops). The OLED gets a parallel render path (`screen_drawcircle` for a clock face, `screen_drawline` for hands, `screen_println` for status text). The NeoPixel ring is updated via `setserialrgb` using `LED_TempR/G/B` and the `LED_intensity` variable.
4. **Tempo plane**: like TokyJukebox, the clock uses a `Time_Counter` integer compared against `Time_CounterMax_int` to mark seconds — **no `timer_every` blocks are used**. This is deliberate: it leaves all 10 user timer slots free (IDs 2..11; 0 and 1 are reserved for Ottoky).

## 3. Block-by-block walkthrough (high level)
1. **Variable preamble** (~30 vars): `Function_Var1/2/3`, `Function_ReadFromMem_Var1`, `Function_Out1`, the `Clock_*` set (`Clock_ActualVal`, `Clock_TargetVal`, `Clock_CountUpDown_bool`, `Clock_Active_bool`), `Game_*` (`Game_ActStep_int/bool`, `Game_ClockMode`, `Game_ClockSetMode`), `LED_*` (`LED_TempR/G/B`, `LED_intensity`), `Time_*`, `TempIndex`, `TempVal`, `TempVal_X/Y`, `TempValLong`, `Input_Reset_bool`.
2. **Glyph table init**: a long ladder of `matrix_set_one` calls writes digit patterns into matrix memory. The pattern is per-pixel because Tokymaker exposes no `draw_matrix8`-style bitmap block; the workaround is to call `matrix_set_one(index, on/off)` for each of 64 pixels.
3. **Procedure definitions**:
   - `def_ReadInput` — reads buttons + touches + analog selector into the state variables.
   - `def_CheckLimitValues` — wraps `Clock_ActualVal` mod 60/24, decides count direction.
   - `def_CheckUpdateSlots` — when actual ≠ target, redraws the matrix digit slot(s).
   - `def_CheckUpdateLED` — recalculates NeoPixel colour/intensity from `LED_intensity`, `Game_ClockMode`.
   - `def_LightLED` — pushes the colour to the strip.
4. **Main repeat**: the four `def_*` calls run every tick, followed by `update_screen()`.

## 4. Hardware wiring
- **8×8 matrix** on the matrix-controller pins → digits / "running" animation. The 69 `matrix_set_one` calls + the 35 `matrix_get` reads imply the project also samples the current matrix state for transition effects.
- **OLED** (I²C) → status (`screen_println`), face (`screen_drawcircle`), hands (`screen_drawline`).
- **NeoPixel ring/strip** on one DIO pin → second-tick LED, brightness driven by `LED_intensity`.
- **Physical buttons** (2× `isbuttonclicked`) → mode switch.
- **Touch pads** (`istouchclicked`) → value increment/decrement.
- **Analog IN** (`read_input`) → either brightness sensor or rotary selector.
- **No buzzer**: TokyClock is silent. If you add chimes on the hour, route a `playnote(23, …)` and remember the 12-timer cap is plenty (this file uses zero timers).

## 5. Audio/timing model
- TokyClock has **no audio**. The "tempo" is a 1 Hz tick produced by counting `main_repeat` iterations against `Time_CounterMax_int`. Because the engine never calls `delayms` inside the main loop, the tick stays accurate provided the render work is bounded.
- For sub-second animations (NeoPixel pulse, matrix scrolling) the program uses inner `repeat_counter` loops (21 of them) inside the render procedures. These are bounded iterations, not asynchronous timers.

## 6. Patterns demonstrated
- **Procedural decomposition** of a complex UI into `def_ReadInput` / `def_CheckLimitValues` / `def_CheckUpdateSlots` / `def_CheckUpdateLED` / `def_LightLED` — a clean MVC-ish split. Best example of "structured Blockly" in the corpus.
- **Per-pixel digit composition on 8×8 matrix** via `matrix_set_one`, used because there is no built-in `draw_matrix8` block.
- **"Actual vs Target" state model**: `Clock_ActualVal` plus `Clock_TargetVal` plus `Clock_CountUpDown_bool` covers both stopwatch (target=∞, count up) and countdown (target=0, count down) without branching the rest of the engine.
- **Edge-detected inputs** via `isbuttonclicked` and `istouchclicked` (built-ins this time, unlike Tokyukelele which rolls its own latches).
- **Counter-driven tempo** (no `timer_every`): same trick as TokyJukebox, leaves all timer slots free.

## 7. Gotchas
- **No `muteout` / `playtone` / `playnote`** are used → none of the audio bugs apply, but the design assumes silence. Re-using TokyClock as a "talking" clock requires picking an OUT pin that is **not** also driving a servo — `playtone` and servo PWM share the same timer and cannot share a pin.
- **OUT value < 60 idles**: irrelevant here because no OUT pin is driven by analog output blocks.
- `timer_every` IDs 0 and 1 are reserved for Ottoky. TokyClock uses 0 user timers, so all 10 remaining slots are free — handy headroom if you bolt on IoT or audio.
- The matrix glyph table is **flat and exhaustive** (one `matrix_set_one` per pixel). Editing the font means touching dozens of blocks; an MCP-authored variant should generate this region programmatically.
- The OLED face uses `screen_drawcircle` + `screen_drawline` rather than a sprite — fast enough, but redrawing every tick is the bulk of the per-frame cost.

## 8. MCP authoring guidance
Reusing this template:
1. **For a new clock face**: replace the glyph table init region. Generate `matrix_set_one(index, on/off)` calls programmatically from a 64-element bit pattern per digit. Keep the rest of `def_CheckUpdateSlots` intact.
2. **For a new mode** (e.g. Pomodoro): add a `Game_ClockMode` value, branch in `def_CheckLimitValues` for the new wrap rules, and reuse the actual-vs-target model.
3. **For audio chimes**: add a buzzer on OUT 23, drop a `playnote` inside `def_CheckUpdateSlots` when the digit slot transitions to `Clock_ActualVal == Clock_TargetVal`, and stay below the 12-timer cap (you can still use the existing counter-based tick — no `timer_every` needed).
4. **For Wi-Fi sync**: the codebase has spare procedure slots; wrap an `iotplatform_publish` of `Clock_ActualVal` inside `def_CheckUpdateLED` so it runs once per tick. Do not call `wifi_set` from inside `main_repeat`.

## 9. Variants table
| File | Variant | Notes |
| --- | --- | --- |
| `xml/tokyclock_v5_sept9_final_4.3.xml` | v5 "Sept 9 Final 4.3" | Only file in the family. ~2219 blocks. |

## 10. Representative XML snippet
```xml
<block type="procedures_defnoreturn">
  <field name="NAME">def_CheckUpdateSlots</field>
  <statement name="STACK">
    <block type="controls_if">
      <value name="IF0">
        <block type="logic_compare">
          <field name="OP">NEQ</field>
          <value name="A"><block type="variables_get"><field name="VAR">Clock_ActualVal</field></block></value>
          <value name="B"><block type="variables_get"><field name="VAR">Clock_TargetVal</field></block></value>
        </block>
      </value>
      <statement name="DO0">
        <block type="repeat_counter">
          <field name="VAR">TempIndex</field>
          <!-- write 64 pixels of the new digit pattern -->
          <statement name="DO">
            <block type="matrix_set_one">
              <value name="index"><block type="variables_get"><field name="VAR">TempIndex</field></block></value>
              <value name="value"><block type="matrix_get"><value name="index"><!-- glyph lookup --></value></block></value>
            </block>
          </statement>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
