# ottoky-arm
**Topic:** robotics-arm · **Secondary:** — · **Complexity:** complex · **Author(s):** root · **Files:** 2

## Objective
Servo-driven robotic arm built on the Ottoky/Tokymaker platform. Demonstrates two control schemes — direct potentiometer-to-servo mapping (`andyarm`) and an inverse-kinematics arccos solver writing the precomputed angles into a static array (`arccos`).

## Hardware required
- Tokymaker board with OLED screen and two onboard buttons (A, B)
- 2-4 servos (shoulder, elbow, wrist, optional gripper)
- dotDrv motor shield on OUT5 (both files declare `dotdrv_init`)
- 2 analog input pots on IN2=33 and IN1=34 for teleop / target input

## Mechanical config
- `andyarm.xml` — 2 servos on **OUT1=23** and **OUT2=26**, plus `dotdrv_init` in setup (declared but the servos are wired direct, not through the shield). Pots on IN2=33 and IN1=34 set angles via `math_map`.
- `arccos.xml` — 4 servos on the **dotDrv shield S1..S4 (60..63)**. The arccos procedure computes joint angles from a target (x,y) and stores per-joint angles in `static_array_set` / `static_array_get` slots; user input via IN1=34 plus button A=0.

## Key blocks used
`dotdrv_init`, `outservo`, `read_input`, `math_map`, `math_arithmetic`, `math_single` (sqrt/abs), `static_array_set`, `static_array_get`, `isbuttonclicked`, `isbuttonpressing`, `print_screen`, `screen_println`, `screen_settextsize`, `procedures_defnoreturn`, `repeat_until`, `text_join_str_num`, `controls_if`.

## Files in this family

| File | Author | Blocks | Topology | Behavior |
|---|---|---|---|---|
| `arccos.xml` | root | 330 | dotDrv S1-S4 | IK arccos solver, stores angles in static arrays, replays them; uses procedures + `repeat_until` for iterative solve |
| `andyarm.xml` | root | 39 | direct OUT1/OUT2 | Two-pot live teleop, prints arm state to OLED, optional `static_array_set` snapshot |

## MCP relevance
Demonstrates the two canonical arm-control idioms on Tokymaker:
- **Live teleop**: `outservo(OUTx, math_map(read_input(INy), 0, 100, min_angle, max_angle))` inside `main_repeat`. Pure stateless function of pot input.
- **Inverse kinematics + replay**: `procedures_defnoreturn` computing joint angles from (x,y), then `static_array_set(slot, index, angle)` for each joint; a separate playback procedure walks the array via `static_array_get`. Pattern reusable for any sequenced multi-axis robot.

Also teaches `dotdrv_init` placement (always before any servo write on the shield) and OLED status readout via `print_screen` + `text_join_str_num`.

## Snippet
From `arccos.xml` — IK angle stored to a static array slot:
```xml
<block type="static_array_set">
  <field name="name">0</field>          <!-- array A -->
  <value name="index"><block type="math_number"><field name="NUM">1</field></block></value>
  <value name="data">
    <block type="math_arithmetic">
      <field name="OP">MULTIPLY</field>
      <value name="A"><block type="math_single">
        <field name="OP">ACOS</field>
        <value name="NUM"><variables_get>...</variables_get></value>
      </block></value>
      <value name="B"><block type="math_number"><field name="NUM">57.2958</field></block></value>  <!-- rad->deg -->
    </block>
  </value>
</block>
```
And from `andyarm.xml` — live teleop:
```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="outservo">
      <field name="output_number">23</field>
      <value name="angle"><block type="math_map">
        <field name="f_min">0</field><field name="f_max">100</field>
        <field name="t_min">0</field><field name="t_max">180</field>
        <value name="value"><block type="read_input">
          <field name="input_number">33</field>
        </block></value>
      </block></value>
    </block>
  </statement>
</block>
```

See `DEEP.md` for the full IK walkthrough.
