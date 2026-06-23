# tokypet
**Topic:** robotics-walker · **Secondary:** educational-basics · **Complexity:** complex · **Author(s):** Ben, Tokypet · **Files:** 7

## Objective
"Tokypet" is an 8-servo quadruped (or quad-leg articulated) pet built on the dotDrv motor shield. The seven files form an iterative development series exploring three gait-generation strategies: a "first-degree polynomial table" (precomputed angle ramps), an "xy interpolation" table (Cartesian foot-tip targets), and a hand-coded running gait. Bookended by a small finished demo (`TokyPet_corriendo`) and an unfinished walking attempt.

## Hardware required
- Tokymaker board with OLED 0x3D
- dotDrv motor shield on OUT5, battery setting 2 (7.4V) or 3 (12V)
- **8 servos** on shield ports S1..S8 (logical pins 60..67) — two per leg × four legs
- 1-3 analog input pots on IN1..IN4 for tuning or gamepad sliders for teleop

## Mechanical config
- All seven files declare `dotdrv_init` and drive servos via shield pins 60..67.
- Two-servo-per-leg convention: hip (S1, S3, S5, S7 = 60, 62, 64, 66) and knee (S2, S4, S6, S8 = 61, 63, 65, 67), or similar; the `firstdegree_table` and `corriendo` variants use only S1..S4 (4 servos, 1 per leg).
- No direct OUTx servos and no buzzer — purely shield-mounted servos.
- Input wiring varies per file (pots on IN2=33, IN3=32, IN4=34 in different files).

## Key blocks used
`dotdrv_init`, `outservo`, `read_input`, `math_map`, `math_arithmetic`, `math_single` (SIN/COS/SQRT), `math_change`, `static_array_set`, `static_array_get`, `procedures_defnoreturn`, `repeat_until`, `timer_every`, `controls_if`, `logic_compare`, `logic_operation`, `text_join_str_num`, `console_print`, `print_screen`/`update_screen`.

## Files in this family

| File | Author | Blocks | Servos | Gait strategy |
|---|---|---|---|---|
| `tokypet_xy_8.xml` | Tokypet | 390 | S1..S8 | xy-foot interpolation, full 8-DOF, multi-pot input |
| `tokypet_xy_interpolation.xml` | Tokypet | 369 | S1..S8 | xy-foot interpolation + `timer_every` cadence |
| `tokypet_xy.xml` | Tokypet | 264 | S1..S8 | xy-foot interpolation, simpler driver |
| `tokypet_firstdegree_table.xml` | Tokypet | 202 | S1..S8 | first-degree polynomial angle table in static array |
| `tokypet_firstdegree_table__ben.xml` | Ben | 181 | S1, S2 only | Ben's 2-servo variant of the polynomial table |
| `tokypet_walking_3_not_done.xml` | Tokypet | 107 | S1..S8 | Hand-coded walking (unfinished) |
| `tokypet_corriendo.xml` | Tokypet | 61 | S1..S4 | Compact "running" demo using only 4 servos |

## MCP relevance
This family is the canonical example of **kinematic interpolation via static arrays** on Tokymaker:
- Foot-tip Cartesian coordinates (x, y) are computed per tick.
- An inverse-kinematic procedure converts (x, y) → joint angles (hip, knee) using law-of-cosines arccos math (same trick as `ottoky-arm/arccos`).
- The resulting angles are written via `outservo` to S1..S8.
- Some variants pre-bake the trajectory into one of the 10 global static arrays via `static_array_set`, then play back per tick via `static_array_get`.
- `timer_every` gates the gait cadence independently of the main loop's 50ms tick.

Whenever the MCP needs to generate a multi-legged walker with a non-trivial gait, this family is the reference.

## Snippet
From `tokypet_xy.xml` — xy → joint angles via arccos and write to S1, S2:
```xml
<!-- compute hip and knee angles from variables x, y -->
<block type="variables_set">
  <field name="VAR">hip</field>
  <value name="VALUE">
    <block type="math_arithmetic">
      <field name="OP">MULTIPLY</field>
      <value name="A"><block type="math_single">
        <field name="OP">ATAN</field>
        <value name="NUM"><block type="math_arithmetic">
          <field name="OP">DIVIDE</field>
          <value name="A"><variables_get>y</variables_get></value>
          <value name="B"><variables_get>x</variables_get></value>
        </block></value>
      </block></value>
      <value name="B"><block type="math_number"><field name="NUM">57.2958</field></block></value>
    </block>
  </value>
  <next>
    <block type="outservo">
      <field name="output_number">60</field>     <!-- S1 hip -->
      <value name="angle"><variables_get>hip</variables_get></value>
      <next><block type="outservo">
        <field name="output_number">61</field>   <!-- S2 knee -->
        <value name="angle"><variables_get>knee</variables_get></value>
      </block></next>
    </block>
  </next>
</block>
```

See `DEEP.md` for the full kinematic recipe and per-file walkthrough.
