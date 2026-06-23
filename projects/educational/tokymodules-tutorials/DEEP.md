# tokymodules-tutorials — Deep Dive

## 1. Overview & teaching goal
Ben's TokyModules series: each file is a self-contained pattern-demo extracted as a "module" to be copy-pasted into other projects. This batch contains two of them: a dynamic-array-name dispatcher and a generic game-loop scaffold. They teach reusable idioms, not features.

(The third "TokyModules_LightLED8x8" file referenced in the original task description does not appear in this family's manifest — its XML is not present in this corpus batch. The fourth, sound-frequencies-module, is a separate family handled by the audio batch.)

## 2. Pattern documented
Two distinct idioms — see §3a and §3b.

## 3. Block-by-block walkthrough

### 3a. `tokymodules_readandwritefromarray_4.2.xml` — array-by-runtime-index dispatcher

**The problem.** `static_array_set` and `static_array_get` only take a **dropdown** field `name` (literal values 0..9 → A,B,C,D,E,F,G,X,Y,Z). You cannot pass the array selector as a variable. So how do you say "write `data` into array number `n` at index `i`" when `n` is computed at runtime?

**The pattern.** Two procedures, `def_ReadFromArray` and `def_WriteToArray`. Each contains a flat chain of 10 `controls_if` blocks:

```
if Function_ReadFromMem_Var1 == 0: Function_Out1 = static_array_get(A, TempIndex)
if Function_ReadFromMem_Var1 == 1: Function_Out1 = static_array_get(B, TempIndex)
...
if Function_ReadFromMem_Var1 == 9: Function_Out1 = static_array_get(Z, TempIndex)
```

Some conditions are written as `var >= N AND var <= N` ranges (idiomatically the same as `==`, possibly for future expansion to multi-array groups).

**Argument passing convention.** Because procedures here are zero-argument, Ben uses global "channel" variables:
- **In**: `Function_ReadFromMem_Var1` (array index 0..9), `TempIndex` (cell 1..16), `Function_Var2` (data, for write).
- **Out**: `Function_Out1` (return value, for read).

Caller pattern: set the inputs, call the procedure, read `Function_Out1`.

**Other notable variables**: `_161`..`_169` appear to be scratch / unused (likely leftover from earlier versions). `ZR/E$zSO4$Wk)ax7#;Du` is `Function_ReadFromMem_Var1`. `Pifi-plsmZ6.N_Zg!!Hb` is `Function_Out1`.

### 3b. `tokymodules_tokygame_base_4.2.xml` — generic game-loop scaffold

**The problem.** Building a Tokymaker game requires re-implementing the same frame-timing, difficulty-ramp and input-debounce logic every time.

**The pattern.** Four procedures plus a shared state set:
- `def_Time_AtStart` — captures `Time_Counter` at the top of a "step", typically after a `clear_screen`.
- `def_ReadInput` — samples `read_input(IN1)` (and possibly buttons) into normalized state vars, debounced via `Game_ActStep_bool`.
- `def_Time_AtEnd` — at the bottom of the step, compares elapsed time vs `Time_CounterMax_int` and decides whether to advance `Game_ActStep_int`.
- `def_Time_ReduceTime` — multiplies `Time_CounterMax_int` by `Time_CounterFactor_float` to ramp difficulty.

Shared state (game variables):
- `Game_Difficulty_int`, `Game_ActStep_int` (current state-machine step), `Game_ActStep_bool` (edge flag).
- `Time_Counter` (frame tick counter), `Time_CounterMax_int` (deadline), `Time_CounterFactor_float` (per-level multiplier), `Time_Clicked_bool`.
- `TempVal`, `TempVal_X`, `TempVal_Y`.
- `LED_ResetBool`.
- Argument channels: `Function_Var1`, `Function_Out1`.

Drawing primitives used: `screen_drawline`, `screen_drawcircle`, `screen_println`, `screen_setcursor`, `screen_settextsize`, `print_screen`, `clear_screen`, `update_screen`. No game-specific art — the scaffold leaves rendering to the caller.

**Frame structure** (in `main_repeat`):
```
clear_screen
call def_Time_AtStart
call def_ReadInput
# (game-specific logic goes here)
call def_Time_AtEnd
if level_advanced: call def_Time_ReduceTime
update_screen
```

## 4. Hardware wiring
- OLED 128×64 (both files).
- Analog input IN1 (TokyGame_Base only — joystick / potentiometer).
- No motors / servos / NeoPixels in either file.

## 5. Why this matters for the MCP
- **Pattern 3a (array dispatcher)** is the ONLY way to do indirect array selection in Tokymaker Blockly. Any program with > 16 elements of state, or that needs to swap "memory banks", will hit this wall and need this exact construction.
- **Pattern 3b (game scaffold)** maps onto any interactive demo with state-machine progression: button-mashers, timing games, reaction tests, even non-game UI flows (multi-screen menus). The `Time_Counter` + `Time_CounterMax_int` + `Time_CounterFactor_float` triplet is reusable as-is.
- **Convention 3c (`Function_Var1` / `Function_Out1` argument channels)** is how Ben works around Blockly procedures being zero-arg in this codebase. The MCP should suggest this idiom whenever a user wants "a function that takes a parameter and returns a value".

## 6. Gotchas
- The dispatcher has O(n) cost — 10 branches every call. For tight inner loops, prefer to inline the specific `static_array_get(literal_name, index)`.
- The procedure-argument channels (`Function_Var1`, `Function_Out1`) are global — not reentrant. Calling `def_WriteToArray` from inside `def_ReadFromArray` (or vice versa) would clobber them.
- The "_int" / "_bool" / "_float" suffixes are documentation only — Blockly variables are untyped, all values are double-precision in the Arduino target.
- `TokyGame_Base` is a **template** — running it as-is produces no visible gameplay; it expects the user to fill in game logic between `def_ReadInput` and `def_Time_AtEnd`.

## 7. Variants table
| File | Pattern | Blocks |
|---|---|---|
| `xml/tokymodules_readandwritefromarray_4.2.xml` | Array-by-variable-index dispatcher | 360 |
| `xml/tokymodules_tokygame_base_4.2.xml` | Generic game-loop scaffold | 518 |

## 8. Representative XML snippet (one arm of the array-dispatcher)
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_operation"><field name="OP">AND</field>
      <value name="A">
        <block type="logic_compare"><field name="OP">GTE</field>
          <value name="A"><block type="variables_get"><field name="VAR">Function_ReadFromMem_Var1</field></block></value>
          <value name="B"><block type="math_number"><field name="NUM">0</field></block></value>
        </block>
      </value>
      <value name="B">
        <block type="logic_compare"><field name="OP">LTE</field>
          <value name="A"><block type="variables_get"><field name="VAR">Function_ReadFromMem_Var1</field></block></value>
          <value name="B"><block type="math_number"><field name="NUM">0</field></block></value>
        </block>
      </value>
    </block>
  </value>
  <statement name="DO0">
    <block type="variables_set"><field name="VAR">Function_Out1</field>
      <value name="VALUE">
        <block type="static_array_get"><field name="name">0</field>
          <value name="index"><block type="variables_get"><field name="VAR">TempIndex</field></block></value>
        </block>
      </value>
    </block>
  </statement>
</block>
```
(This is the `n == 0` arm — selects array A. Nine more identical arms follow for B..Z.)
