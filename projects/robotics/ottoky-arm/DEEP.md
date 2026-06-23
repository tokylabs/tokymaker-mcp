# ottoky-arm — Deep Dive

## 1. Overview
Two-file family demonstrating a robotic arm on the Tokymaker. Despite the name, neither file uses the canonical `ottoky_init` API — both are servo-arm programs that happen to share the Ottoky chassis. The two files form a teaching pair:
- `andyarm.xml` (39 blocks) — minimal direct-teleop, "one pot = one joint".
- `arccos.xml` (330 blocks) — full inverse-kinematics solver with a 4-DOF arm whose joint angles are computed from a Cartesian target via the arccos law of cosines, stored in static arrays, then played back.

## 2. Mechanical & electrical model
**`andyarm`**: a 2-DOF arm.
- Shoulder servo on **OUT1=23**, elbow on **OUT2=26**.
- Pots on **IN2=33** and **IN1=34** are mapped 0..100 → 0..180° via `math_map`.
- `dotdrv_init(battery=2, port=27)` is declared in the setup region even though the two servos are wired direct — included so that the same physical chassis can host shield-mounted accessories without re-flashing.
- OLED prints live joint angles with `text_join_str_num`.

**`arccos`**: a 4-DOF arm using the dotDrv shield.
- Servos S1..S4 → logical pins 60..63 → physical shield ports S1..S4.
- One analog input IN1=34 (target) and button A=0 (commit/cycle).
- Variables: `x`, `y` (Cartesian target), `joint1`, `joint2`, `joint3`, `base`, `head`, `degree`.
- 10 static arrays (A..G, X, Y, Z) available — `arccos` uses arrays 0 (A) and likely 1 (B) to hold per-joint angle sequences for replay.

## 3. Architecture
**`andyarm` super-loop:**
```
main_repeat:
  outservo OUT1 = map(IN2, 0..100, 0..180)
  outservo OUT2 = map(IN1, 0..100, 0..180)
  clear_screen
  print_screen "J1: " + servoAngle1
  screen_println
  print_screen "J2: " + servoAngle2
  update_screen
  (optional) if button A clicked -> static_array_set snapshot
```

**`arccos` two-phase architecture:**
```
Phase 1 (calibration / target capture):
  repeat_until (button A clicked):
    read x, y from IN1 (one at a time, gated by button presses)
    compute joint angles via procedures_defreturn arccos(...)
    static_array_set A[i] = angle
    print joint values to OLED

Phase 2 (playback):
  main_repeat:
    for i in 1..N:
      outservo S1 = static_array_get(A, i_base)
      outservo S2 = static_array_get(A, i_shoulder)
      outservo S3 = static_array_get(A, i_elbow)
      outservo S4 = static_array_get(A, i_wrist)
      delayms
```

The IK math itself uses `math_single` (ABS, SQRT, ACOS) plus `math_arithmetic`. Arccos returns radians; the program multiplies by `180/π ≈ 57.2958` to get degrees that fit the 0..180 servo range. The law of cosines is implemented inline:
- `joint2 = acos((L1² + L2² - r²) / (2·L1·L2))` where `r² = x² + y²`.
- `joint1 = atan2(y, x) - acos((L1² + r² - L2²) / (2·L1·r))` (atan2 emulated with arccos + sign checks).

## 4. Block-by-block walkthrough

### `andyarm.xml`
1. `dotdrv_init(battery, port=27)` — setup-only, runs `dotDrvStart`.
2. `main_repeat` body:
   - `outservo(23, math_map(read_input(33), 0, 100, 0, 180))` — shoulder live-map.
   - `outservo(26, math_map(read_input(34), 0, 100, 0, 180))` — elbow live-map.
   - `clear_screen` → `print_screen("J1: " + a1)` → `screen_println` → `print_screen("J2: " + a2)` → `update_screen` (OLED feedback).
3. `controls_if` on `isbuttonclicked(A=0)` — optional `static_array_set(A, idx, currentAngle)` to capture a pose; `math_change` increments idx.

### `arccos.xml` (clusters)
1. **Setup**: `dotdrv_init(battery=2, port=27)`, variable initialization.
2. **`procedures_defnoreturn` IK solver**: takes implicit `x`, `y`; computes `joint1..joint3` using `math_single(SQRT)`, `math_arithmetic`, `math_single(ACOS)`, and converts to degrees.
3. **Capture loop** (`repeat_until` gated on button click): writes resulting angles into static array A at indices 1..N via `static_array_set`.
4. **Playback `main_repeat`**: iterates the array, writes each angle out via `outservo` to S1..S4 (pins 60..63), with `delayms` between frames. `screen_println` shows the current target.

## 5. Hardware wiring

| File | Servo | Pin | Role |
|---|---|---|---|
| andyarm | shoulder | OUT1=23 | base rotation / shoulder |
| andyarm | elbow | OUT2=26 | elbow |
| arccos | S1 | 60 (dotDrv) | base |
| arccos | S2 | 61 (dotDrv) | shoulder |
| arccos | S3 | 62 (dotDrv) | elbow |
| arccos | S4 | 63 (dotDrv) | wrist / gripper |

Pots: IN1=34, IN2=33. Buttons: A=0 (capture/cycle). OLED 0x3D.

## 6. Patterns demonstrated
- **Static-array trajectory recording.** `static_array_set(name, index, angle)` during a capture phase, `static_array_get` during playback — the canonical Tokymaker pattern for any sequenced multi-axis motion (also used by `tokypet`).
- **Inverse kinematics with stock math blocks.** No `Math.atan2` block exists in Tokymaker; arccos + sign reasoning emulates it. The constant `180/π` is hard-coded as `57.2958`.
- **OLED telemetry.** `text_join_str_num` chains a label string with a numeric variable into `print_screen` calls, terminated by `update_screen` once per tick.
- **`dotdrv_init` always before any servo write** — both files put it in the setup region even when the active servos are not on the shield (defensive practice).
- **Live teleop vs replay** — the two files are deliberate didactic opposites.

## 7. Gotchas
- **`arccos` returns radians**; the firmware `outservo` expects 0..180 (degrees). Forgetting the `× 57.2958` multiplier produces wildly small or NaN servo writes.
- **IK has unreachable points**. The arccos arguments must lie in [-1, 1]; the program does not clamp them — out-of-reach targets produce silent NaN that `outservo` will clamp to 0.
- **Servo speed jerk** when jumping from one IK solution to another is not smoothed — see the `ottoky-face-servo` family for the soft-start/EMA recipe to layer on top.
- **`dotdrv_init` is required only for the shield servos** (S1..S8). Direct OUT1/OUT2 servos in `andyarm` would work without it; it is present anyway for hardware-agnosticism.
- **Static arrays are 16 elements long**; longer trajectories must use multiple arrays (A, B, C…). The MCP must remember the 16-cell cap.

## 8. MCP authoring guidance
When generating a new arm program:
1. **2-3 DOF arms with live pots** → follow `andyarm` exactly: one `outservo` per joint, one `math_map(read_input)` per servo, all inside `main_repeat`. No procedures necessary.
2. **4+ DOF with target-coordinate input** → follow `arccos`:
   - Define `procedures_defnoreturn solve_ik` that reads `x`, `y` and writes `joint1..jointN` globals.
   - In the capture phase, increment an index variable and call `static_array_set(A, idx, jointN)` for each joint.
   - In playback, loop over indices and emit `outservo` per joint with a small `delayms` between frames.
3. **Always include `dotdrv_init`** if using S1..S8 pins. Battery: 2 (7.4V) is the most common choice in this corpus.
4. **Always end OLED updates with `update_screen`** — `print_screen` alone does not flush.
5. **For radians→degrees**, use the literal `57.2958`. Do not assume a degrees mode on `math_single(ACOS)`.

## 9. Variants table

| File | DOF | Control mode | Topology | IK? |
|---|---|---|---|---|
| `andyarm.xml` | 2 | live pot teleop | direct OUTx | no |
| `arccos.xml` | 4 | record-then-replay from IK solver | dotDrv S1..S4 | yes (arccos + law of cosines) |

## 10. Representative XML snippet
The IK angle conversion and array write from `arccos.xml`:
```xml
<block type="static_array_set">
  <field name="name">0</field>                     <!-- array A -->
  <value name="index"><variables_get id="...">degree</variables_get></value>
  <value name="data">
    <block type="math_arithmetic">
      <field name="OP">MULTIPLY</field>
      <value name="A">
        <block type="math_single">
          <field name="OP">ACOS</field>
          <value name="NUM">
            <block type="math_arithmetic">
              <field name="OP">DIVIDE</field>
              <value name="A"><!-- (L1^2 + L2^2 - r^2) --></value>
              <value name="B"><!-- 2*L1*L2 --></value>
            </block>
          </value>
        </block>
      </value>
      <value name="B"><block type="math_number"><field name="NUM">57.2958</field></block></value>
    </block>
  </value>
</block>
```
And the playback loop:
```xml
<block type="repeat_until">
  <value name="BOOL"><block type="isbuttonclicked"><field name="pin">0</field></block></value>
  <statement name="DO">
    <block type="outservo">
      <field name="output_number">60</field>      <!-- S1 base -->
      <value name="angle">
        <block type="static_array_get">
          <field name="name">0</field>
          <value name="index"><variables_get id="...">degree</variables_get></value>
        </block>
      </value>
      <!-- ...next: S2 elbow, S3 wrist, delayms, math_change degree+=4 -->
    </block>
  </statement>
</block>
```
