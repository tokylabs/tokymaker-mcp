# tokypet — Deep Dive

## 1. Overview
"Tokypet" is an 8-servo quadrupedal pet — four legs × two servos (hip + knee) — wired through the dotDrv motor shield on OUT5. The seven files in this family chart an iterative search for a workable gait, organized roughly by date and ambition:

1. `tokypet_corriendo.xml` — 4-servo "running" toy gait (one servo per leg, no knee).
2. `tokypet_firstdegree_table*.xml` — gait stored as a linear-ramp ("first-degree polynomial") angle table in a static array.
3. `tokypet_xy.xml` → `tokypet_xy_interpolation.xml` → `tokypet_xy_8.xml` — full xy foot-tip interpolation with IK, increasing in scope.
4. `tokypet_walking_3_not_done.xml` — abandoned hand-coded walking attempt.

The interesting MCP signal is the **xy-interpolation** pattern: parametrize the foot tip in Cartesian space (x, y), compute (hip, knee) angles via inverse kinematics each tick, and either play through a pre-baked array or compute live.

## 2. Mechanical & electrical model
- dotDrv shield on OUT5, `dotdrv_init(battery=2 or 3, port=27)`.
- 8 servos on S1..S8 (pins 60..67). Mapping (typical):

| Leg | Hip | Knee |
|---|---|---|
| Front-left | S1=60 | S2=61 |
| Front-right | S3=62 | S4=63 |
| Rear-left | S5=64 | S6=65 |
| Rear-right | S7=66 | S8=67 |

- 4-servo variants (`corriendo`, `firstdegree_table__ben`) use only S1..S4, treating each leg as a single hip rotator.
- Inputs: pots on IN1=34 / IN2=33 / IN3=32 set step size, speed, and stride height in the xy variants.
- No buzzer, no NeoPixel, no head sensors — pure servo work.

## 3. Architecture

### 3a. Polynomial table gait (`firstdegree_table*`)
```
Setup:
  dotdrv_init(...)
  for i in 1..16:
    static_array_set(A, i, lerp(start, end, i/16))
Main loop:
  for i in 1..16:
    outservo(S1, static_array_get(A, i))
    outservo(S2, static_array_get(B, i))   # B array for second servo, if 2-DOF
    delayms(STEP_MS)
```
The trajectory is one full leg cycle, sampled at 16 points. By keeping the cycle entirely in array memory, the inner loop is just gets + writes — no per-tick math.

### 3b. xy foot-tip interpolation (`tokypet_xy*`)
```
Setup:
  dotdrv_init(...)
  Define procedure ik(x, y) -> sets globals hip, knee
Main loop (gated by timer_every or main_repeat tick):
  phase = repeat_counter mod CYCLE_LENGTH
  x = X_HOME + AMPLITUDE_X * sin(phase * 2π / CYCLE_LENGTH)
  y = Y_HOME + AMPLITUDE_Y * abs(sin(phase * 2π / CYCLE_LENGTH))     # lift only above home
  ik(x, y)
  outservo(S1, hip); outservo(S2, knee)
  # repeat for other 3 legs with phase offsets (typically 0, π/2, π, 3π/2)
```
This is the canonical walking-robot recipe: parametrize the foot tip on a closed curve in body-frame Cartesian coordinates, solve IK per tick, and offset the four legs by quarter-cycles for a trot or wave gait.

### 3c. Pre-baked xy interpolation (`tokypet_xy_interpolation`)
A hybrid: at setup, run the IK over a 16-point xy cycle and write the resulting joint angles into static arrays A (hip) and B (knee). At runtime, just walk the arrays — no IK math in the hot loop. `timer_every` paces the playback so the gait cadence is independent of the 50ms main-loop tick.

## 4. Block-by-block walkthrough (per file)

### 4.1 `tokypet_corriendo.xml` (61 blocks)
Simplest in the family. Variables for each leg's current angle. `procedures_defnoreturn` per movement primitive (forward/back). `main_repeat`: calls procedures in sequence, each procedure doing 4 `outservo` calls with `math_arithmetic` to oscillate angles. No arrays, no IK.

### 4.2 `tokypet_firstdegree_table.xml` (202 blocks)
Full 8-servo program. Setup phase uses `repeat_until` to fill arrays A (and likely B, C, …) with linear-ramp values via `static_array_set(name, i, base + slope * i)` where `slope` is computed once. Main loop iterates index 1..16, reads via `static_array_get`, writes 8 servos. Pot on IN1=0 selects gait variant via `controls_if`.

### 4.3 `tokypet_firstdegree_table__ben.xml` (181 blocks, Ben's variant)
2-servo simplification of 4.2: only S1, S2 driven. Adds OLED `print_screen` telemetry with `text_join_str_num` (e.g. "i=" + index, "ang=" + angle) and `console_print` of every step. Pot on IN1=34 sets speed.

### 4.4 `tokypet_xy.xml` (264 blocks)
First xy variant. Defines `solve_ik(x, y)` procedure using `math_single(ATAN)` / `math_single(ACOS)` / `math_single(SQRT)`. `math_arithmetic(MULTIPLY)` by 57.2958 to convert radians to degrees. Stores `hip_angle`, `knee_angle` globals. `main_repeat` computes a phase per leg (offset by repeat_counter modulo or by leg-specific constants), calls `solve_ik`, writes the appropriate S-pin. Pots on IN2/IN3 tune amplitude.

### 4.5 `tokypet_xy_interpolation.xml` (369 blocks)
Same kinematics as 4.4 but with a setup phase that walks a 16-point cycle, runs `solve_ik` for each, and writes the result into two static arrays. `timer_every(50ms)` then advances the playback index per tick — decoupling the gait cadence from the 50ms tick rate of `main_repeat` and from the IK cost. Logic_operation gates allow pause/resume on an input.

### 4.6 `tokypet_xy_8.xml` (390 blocks)
Largest. Same idea as 4.5 but with **per-leg independent arrays** and per-leg `phase_offset` variables so each leg traces its own xy curve. Includes `console_print` debug telemetry, multi-pot input on IN1/IN2/IN3 for live tuning, and `repeat_counter`-based phase modulation.

### 4.7 `tokypet_walking_3_not_done.xml` (107 blocks, incomplete)
A hand-coded walking attempt — multiple procedures with hard-coded servo writes per leg, no IK. The "_not_done" suffix is the author's own marker; the program contains gaps where transitions should be (visible in the loose `controls_if` branches without consistent bodies). Useful as a negative example of how *not* to organize a gait.

## 5. Hardware wiring

| Servo | Pin | Role | Files using it |
|---|---|---|---|
| S1 | 60 | FL hip / leg 1 | all |
| S2 | 61 | FL knee | xy variants, firstdegree, walking |
| S3 | 62 | FR hip / leg 2 | xy, firstdegree, walking, corriendo |
| S4 | 63 | FR knee | xy, firstdegree, walking, corriendo |
| S5 | 64 | RL hip / leg 3 | xy, firstdegree, walking |
| S6 | 65 | RL knee | xy, firstdegree, walking |
| S7 | 66 | RR hip / leg 4 | xy, firstdegree, walking |
| S8 | 67 | RR knee | xy, firstdegree, walking |
| OUT5 | 27 | dotDrv attach | all |
| IN1..IN3 | 34/33/32 | tuning pots | xy variants |
| IN1 | 0 (button A) | mode select | some firstdegree |

## 6. Patterns demonstrated
- **Static-array pre-baked trajectory** — fill arrays in setup, play back via index in the hot loop. The pattern of choice when IK is expensive or precise timing matters.
- **Inverse kinematics via arccos / atan** — `math_single(ATAN)` and `math_single(ACOS)` with manual radians→degrees conversion (×57.2958). The corpus has no atan2; use sign reasoning around atan + acos.
- **Phase-offset legs** — four legs trace the same xy curve with phase offsets (0°, 90°, 180°, 270°) for a wave or trot gait. Each leg writes two `outservo` calls per tick.
- **`timer_every` for gait cadence** — separates "how fast we step" from "how fast we update sensors / OLED". Required when the IK math is too slow to run at the default 50ms tick or when slower gait cadence is desired.
- **Per-leg arrays** — when the gait is asymmetric (e.g., turning), each leg gets its own array slot (A, B, C, D, E, F, G, X for 8 servos × 1 phase = 8 arrays; the firmware exposes 10).
- **Pot-tunable parameters** — amplitude_x, amplitude_y, stride frequency all sourced from `read_input` mapped via `math_map`, allowing live demo tuning.

## 7. Gotchas
- **Static arrays are 16 elements long.** A cycle longer than 16 phases must span multiple arrays or recompute live.
- **No `Math.atan2`** — the IK code must split into quadrant cases or stick to a fixed quadrant.
- **Servo angles drift outside 0..180** if the IK target is unreachable. `outservo` clamps silently to 0..180.
- **8 servos × 50mA stall current is heavy** — battery setting 3 (12V) and a fresh battery are recommended for the 8-servo variants; otherwise brown-out resets are common mid-gait.
- **`timer_every` IDs**: even if the program does not include `ottoky.h`, IDs 0 and 1 are reserved by firmware. Start user timers at ID 2 (the firmware auto-increments).
- **`tokypet_walking_3_not_done.xml` is incomplete** — do not use it as a template.
- **dotDrv `dotServoSet(pin-60, angle)`** is the underlying call — the 60-offset means pin 60 = S1, not the 60th servo.

## 8. MCP authoring guidance
When generating a new walker / multi-legged robot:
1. **Choose a strategy first**:
   - Few servos (≤4), short cycle → polynomial-table approach (`firstdegree_table`).
   - Full quadruped with non-trivial foot path → xy interpolation (`tokypet_xy*`).
   - Show-only demo without IK → hand-coded angle pairs (`corriendo`).
2. **Always pre-bake when the IK is non-trivial**. Setup-time IK + array playback runs an order of magnitude faster in the hot loop than live IK.
3. **One static array per servo** (A, B, C, D, E, F, G, X — 8 arrays for 8 servos). Reserve Y, Z for telemetry / debugging.
4. **Use `timer_every`** to drive the gait phase advance, not `delayms` inside the loop — the latter blocks the main loop and disables other branches (sensors, OLED).
5. **Convert radians to degrees explicitly** with `× 57.2958`. Tokymaker servos expect degrees.
6. **Pots for tuning**: at least one pot for speed; optionally one for stride height. Map 0..100 → physical range with `math_map`.
7. **Always include `dotdrv_init`** as the first block in setup region; battery setting 2 for standard packs, 3 for 12V.

## 9. Variants table

| File | Servos | Gait | IK at runtime | Pre-baked table | Cadence source | Status |
|---|---|---|---|---|---|---|
| tokypet_corriendo | 4 (S1..S4) | hand-coded | no | no | `delayms` | finished demo |
| tokypet_firstdegree_table | 8 (S1..S8) | linear ramp per servo | no | yes (arrays A..) | `delayms` or counter | working |
| tokypet_firstdegree_table__ben | 2 (S1, S2) | linear ramp | no | yes | `delayms` | working |
| tokypet_xy | 8 (S1..S8) | xy circle | yes | no | `main_repeat` tick | working |
| tokypet_xy_interpolation | 8 (S1..S8) | xy circle | no | yes | `timer_every` | working |
| tokypet_xy_8 | 8 (S1..S8) | xy per-leg | mixed | yes (per leg) | `timer_every` | most ambitious |
| tokypet_walking_3_not_done | 8 (S1..S8) | hand-coded | no | no | inconsistent | **incomplete** |

## 10. Representative XML snippet
The pre-bake setup phase from `tokypet_xy_interpolation.xml` — fill array A with IK-derived hip angles for a 16-point xy cycle:
```xml
<block type="variables_set">
  <field name="VAR">i</field>
  <value name="VALUE"><block type="math_number"><field name="NUM">1</field></block></value>
  <next><block type="repeat_until">
    <value name="BOOL">
      <block type="logic_compare"><field name="OP">GT</field>
        <value name="A"><variables_get>i</variables_get></value>
        <value name="B"><block type="math_number"><field name="NUM">16</field></block></value>
      </block>
    </value>
    <statement name="DO">
      <!-- compute x, y for phase i -->
      <block type="variables_set"><field name="VAR">x</field>
        <value name="VALUE"><!-- X_HOME + AMP * sin(i*2π/16) --></value>
        <next><block type="variables_set"><field name="VAR">y</field>
          <value name="VALUE"><!-- Y_HOME + AMP * |sin(i*2π/16)| --></value>
          <next>
            <!-- call IK -->
            <block type="procedures_callnoreturn">
              <mutation name="solve_ik"/>
              <next>
                <block type="static_array_set">
                  <field name="name">0</field>             <!-- array A -->
                  <value name="index"><variables_get>i</variables_get></value>
                  <value name="data"><variables_get>hip</variables_get></value>
                  <next><block type="static_array_set">
                    <field name="name">1</field>          <!-- array B -->
                    <value name="index"><variables_get>i</variables_get></value>
                    <value name="data"><variables_get>knee</variables_get></value>
                    <next><block type="math_change">
                      <field name="VAR">i</field>
                      <value name="DELTA"><block type="math_number"><field name="NUM">1</field></block></value>
                    </block></next>
                  </block></next>
                </block>
              </next>
            </block>
          </next>
        </block></next>
      </block>
    </statement>
  </block></next>
</block>
```
And the playback in the main loop:
```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="controls_if">
      <value name="IF0"><block type="timer_every">
        <field name="period">100</field><field name="unit">0</field>
      </block></value>
      <statement name="DO0">
        <block type="outservo">
          <field name="output_number">60</field>         <!-- S1 hip -->
          <value name="angle"><block type="static_array_get">
            <field name="name">0</field>
            <value name="index"><variables_get>phase</variables_get></value>
          </block></value>
          <next><block type="outservo">
            <field name="output_number">61</field>      <!-- S2 knee -->
            <value name="angle"><block type="static_array_get">
              <field name="name">1</field>
              <value name="index"><variables_get>phase</variables_get></value>
            </block></value>
            <next><block type="math_change"><field name="VAR">phase</field>
              <value name="DELTA"><block type="math_number"><field name="NUM">1</field></block></value>
            </block></next>
          </block></next>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
