# stepper-motor
**Topic:** educational-basics · **Secondary:** — · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

## Concept taught
Drive a unipolar 4-pole stepper motor through M1/M2 of the dotDrv motor shield by stepping through a 4-phase direction sequence.

## Hardware required
- dotDrv Motor Shield on OUT5, battery setting 1 (3.7V)
- 4-pole stepper motor wired across M1 and M2

## Key blocks used
`dotdrv_init`, `outputState` (on M1=60, M2=61), `output` (PWM 100% on M1/M2), `controls_repeat_ext`, `delayms`, `procedures_defnoreturn`, `procedures_callnoreturn`

## Files in this family
| File | Author | Complexity | Notes |
|---|---|---|---|
| `xml/stepper-motor-4-poles.xml` | root | intermediate | 51 blocks |

## What an LLM should learn from this
- **Step-table-as-procedures pattern**: each of the four phase combinations is wrapped in its own zero-argument procedure (`1`, `2`, `3`, `4`). The main loop calls them in order with a fixed delay — the simplest possible state machine. Direction pairs `(M1,M2)` are `(T,T) → (F,T) → (F,F) → (T,F)`, the standard full-step sequence.
- **`outputState` then `output` ordering on Mx**: for motor-shield motors, you first set direction (`outputState(Mx, T/F)` → `dotMotorDirection`) and then speed (`output(Mx, 100)` → `dotMotorSpeed`). Both calls are required per step.
- **Step rate via `delayms`**: 10 ms between steps controls RPM; lower delay = faster but lower torque. This is the knob to tune.

## Snippet
```
setup:
  dotdrv_init(battery=1, port=OUT5)

main:
  repeat 35:
    call step1; delay 10ms
    call step2; delay 10ms
    call step3; delay 10ms
    call step4; delay 10ms

step1: outputState(M1,T); output(M1,100); outputState(M2,T); output(M2,100)
step2: outputState(M1,F); output(M1,100); outputState(M2,T); output(M2,100)
step3: outputState(M1,F); output(M1,100); outputState(M2,F); output(M2,100)
step4: outputState(M1,T); output(M1,100); outputState(M2,F); output(M2,100)
```
