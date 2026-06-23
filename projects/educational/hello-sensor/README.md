# Hello Sensor
**Topic:** educational-basics · **Complexity:** beginner · **Source:** mini-projects-to-start · **Files:** 1

## Objective
Minimal beginner program — show a live IN1 sensor reading on the OLED. The canonical 'read a sensor and display it' starting point.

## Hardware required
OLED 128x64 (built in) + an analog input on IN1 (pin 34), e.g. a rotation knob.

## What it teaches
`text_join_str_num` formats `"Value " + read_input(34)` (a string label + a numeric value) in one block, then the canonical OLED frame: `update_screen` (flush) -> `delayms` -> `clear_screen` (so it doesn't smear).

## Key blocks used
`main_repeat`, `print_screen`, `text_join_str_num`, `read_input`, `update_screen`, `delayms`, `clear_screen`

## Files in this family
| File | Blocks | Complexity |
|------|--------|------------|
| `xml/hello-sensor.xml` | 9 | beginner |

## MCP relevance
Canonical clone-and-adapt target for this single concept. Extracted from the
community `mini-projects-to-start` sampler, enabled and made standalone.
Hardware-validated: clean validate, 4004-byte cloud patch, flashes on a
real Tokymaker.

### Adapting it
Change the label text; read a different input pin; replace the fixed `delayms` with `timer_every` for a flicker-free readout.
