# tokymodules-tutorials
**Topic:** educational-basics · **Secondary:** — · **Complexity:** complex · **Author(s):** Ben · **Files:** 2 · **Hero:** yes (see `DEEP.md`)

## Concept taught
Two self-contained pattern-demos from Ben's TokyModules series — each illustrates a reusable idiom you can copy into other projects.

## Hardware required
- OLED 128×64 (both files)
- Analog inputs (TokyGame_Base uses IN1)

## Key blocks used
`static_array_set`, `static_array_get`, `read_input`, `procedures_defnoreturn`, `procedures_callnoreturn`, `print_screen`, `screen_setcursor`, `screen_settextsize`, `screen_println`, `screen_drawline`, `screen_drawcircle`, `clear_screen`, `update_screen`, `controls_repeat_ext`, `repeat_counter`, `math_change`, `console_print`

## Files in this family
| File | Author | Complexity | Pattern |
|---|---|---|---|
| `xml/tokymodules_readandwritefromarray_4.2.xml` | Ben | complex | 360 blocks — array-name dispatcher (see DEEP §3a) |
| `xml/tokymodules_tokygame_base_4.2.xml` | Ben | complex | 518 blocks — generic game loop scaffold (see DEEP §3b) |

## What an LLM should learn from this
- **Array-by-variable-index dispatcher**: `static_array_get`/`set` only accept a literal array-name dropdown (0..9 → A..G,X,Y,Z). To pick the array at runtime, wrap a chain of 10 `if (var == N) → array_get(N, ...)` statements inside a procedure. `def_ReadFromArray` / `def_WriteToArray` are the canonical example.
- **Game-loop scaffold**: `def_Time_AtStart` → `def_ReadInput` → game logic → `def_Time_AtEnd` → `def_Time_ReduceTime` — separates frame timing, input sampling and difficulty ramp into reusable procedures with `Time_Counter`, `Time_CounterMax_int`, `Time_CounterFactor_float`, `Game_ActStep_int`/`bool`, `Game_Difficulty_int` as the shared state.
- **Variable naming convention**: Ben uses suffixes `_int`, `_bool`, `_float` to encode type, and `Function_Var1`/`Function_Out1` for procedure-local "argument" channels (since Blockly procedures here are noreturn / no-arg).

## Snippet
See `DEEP.md` for per-pattern walkthroughs.
