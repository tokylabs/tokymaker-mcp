# TokyClock
**Topic:** clock-timer · **Secondary:** display-matrix-led, display-strip-led · **Complexity:** complex · **Author(s):** Ben · **Files:** 1 (v5, ~2219 blocks)

## Objective
Ben's hero "TokyClock" — a multi-mode digital clock and timer that renders large digits on the 8×8 matrix, draws a secondary face on the OLED, and uses a NeoPixel ring for visual ticks. Modes include count-up / count-down and a settings UI driven by physical buttons and touch pads.

## Hardware required
- 8×8 LED matrix (`matrix_set_one`, `matrix_set_all`, `matrix_get`) — primary digit display.
- OLED screen for secondary readout (`screen_drawcircle`, `screen_drawline`, `screen_println`, `screen_setcursor`).
- NeoPixel ring/strip (`setserialrgb`, `clrserialrgb`) — `LED_intensity`, `LED_TempR/G/B` variables.
- Physical buttons (`isbuttonclicked`) — mode select.
- Touch inputs (`istouchclicked`) — value increment/decrement.
- Analog input (`read_input`) — likely brightness or potentiometer-based selector.
- No buzzer — this clock is silent.

## Key blocks used
`main_repeat`, `procedures_defnoreturn` (`def_ReadInput`, `def_CheckLimitValues`, `def_CheckUpdateSlots`, `def_CheckUpdateLED`, `def_LightLED`), `matrix_set_one`, `matrix_set_all`, `matrix_get`, `screen_drawcircle`, `screen_drawline`, `screen_setcursor`, `screen_settextsize`, `screen_println`, `print_screen`, `clear_screen`, `update_screen`, `isbuttonclicked`, `istouchclicked`, `read_input`, `setserialrgb`, `clrserialrgb`, `controls_if`, `controls_repeat_ext`, `repeat_counter`, `math_arithmetic`, `math_change`, `logic_compare`, `logic_operation`, `logic_boolean`, `variables_set`/`get`.

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/tokyclock_v5_sept9_final_4.3.xml` | Single Ben file ("v5, final 4.3"). 5 procedure definitions, 69 `matrix_set_one` calls (the digit glyph table), 21 nested `repeat_counter` loops for matrix scanning. | 2219 | complex |

## MCP relevance
Hero example for clock-face rendering and BCD-style digit composition on the matrix. See `DEEP.md` for full architecture, the `Clock_CountUpDown_bool` mode model, the `def_LightLED` LED-mapping routine, and adaptation guidance.

## Snippet (digit-update sketch)
```text
def_CheckUpdateSlots():
  if Clock_ActualVal != Clock_TargetVal:
      # decompose into digits and write each one to matrix
      tens = (Clock_ActualVal / 10) % 10
      ones = Clock_ActualVal % 10
      for px in 0..63: matrix_set_one(px, digit_pattern(tens, ones, px))

main_repeat:
  def_ReadInput()
  def_CheckLimitValues()
  def_CheckUpdateSlots()
  def_CheckUpdateLED()
  update_screen()
```
