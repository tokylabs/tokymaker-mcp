# Hello Motor
**Topic:** educational-basics · **Complexity:** beginner · **Source:** mini-projects-to-start · **Files:** 1

## Objective
Minimal beginner program — a servo angle follows the IN1 rotation knob (0..180 degrees). The canonical 'move a servo' starting point.

## Hardware required
Servo on OUT1 (pin 23) + rotation sensor on IN1 (pin 34).

## What it teaches
`outservo` takes an angle 0..180 directly (no PWM ticks). `math_mapinput(IN1, 0, 180)` linearly maps the analog knob into the servo's range — forget the map and the servo barely moves.

## Key blocks used
`main_repeat`, `outservo`, `math_mapinput`

## Files in this family
| File | Blocks | Complexity |
|------|--------|------------|
| `xml/hello-motor.xml` | 3 | beginner |

## MCP relevance
Canonical clone-and-adapt target for this single concept. Extracted from the
community `mini-projects-to-start` sampler, enabled and made standalone.
Hardware-validated: clean validate, 3908-byte cloud patch, flashes on a
real Tokymaker.

### Adapting it
Swap the knob for a fixed angle (a `math_number`) to park the servo; change the `max` to limit travel; sweep automatically with a counter variable (see `hello-screen` for the counter idiom).
