# ottoky-face-servo
**Topic:** robotics-walker · **Secondary:** — · **Complexity:** advanced · **Author(s):** face · **Files:** 2

## Objective
Reference implementation of **servo soft-start with an EMA (exponential moving average) filter** on the Tokymaker. The two files are an experimental pair — one with extended OLED console logging and timer-based scheduling, one without. Originally intended for an "Ottoky face" servo (head turn / eye tilt) but the pattern generalizes to any servo where you need to avoid first-tick jerks and pot-noise jitter.

## Hardware required
- Tokymaker board with OLED 0x3D
- 1 servo on dotDrv shield port S1
- dotDrv motor shield on OUT5
- 1 analog input pot on IN1=34 for target angle

## Mechanical config
- Single servo on **S1=60** (motor shield).
- `dotdrv_init(battery, port=27)` mandatory.
- Pot on **IN1=34** read each tick, mapped via `math_mapinput(IN1, 0, 180)` into a target angle.
- Soft-start ramps the servo from a parked angle to the EMA-filtered target over the first N ticks; thereafter, target tracks pot smoothly.

## Key blocks used
`dotdrv_init`, `outservo`, `read_input`, `math_mapinput`, `math_map`, `math_arithmetic`, `math_single`, `controls_if`, `controls_repeat_ext`, `repeat_counter`, `delayms`, `timer_every` (test variant only), `screen_setcursor`, `text_join_str_num`, `console_print`, `procedures_defnoreturn`, `variables_set/get`.

## Files in this family

| File | Author | Blocks | Notable |
|---|---|---|---|
| `servo-motor-soft-start-+-ema-filter-test.xml` | face | 191 | Adds `timer_every` for scheduled sampling, console_print telemetry, an extra inner `controls_repeat_ext` for ramp tuning |
| `servo-motor-soft-start-+-ema-filter.xml` | face | 155 | Cleaned production version: just the soft-start + EMA inside `main_repeat` |

## MCP relevance
This family is the reference pattern for **smooth servo motion** anywhere in the corpus. Two reusable techniques:
1. **EMA filter** — `filtered = alpha * raw + (1 - alpha) * filtered_prev` with alpha typically 0.1..0.2. Implemented in Blockly with `math_arithmetic` and `variables_set/get` only; no native filter block.
2. **Soft-start ramp** — on the first N ticks (`repeat_counter` ≤ N), interpolate `outservo` from the park angle toward `filtered` linearly. After the ramp completes, drive directly from the filtered value.

Both techniques are layerable on top of any arm/walker/face program in the corpus; the patterns demonstrated here should be the default for new servo-using programs the MCP generates.

## Snippet
EMA filter core (Blockly-emitted, paraphrased):
```xml
<!-- ema_target = alpha * raw + (1 - alpha) * ema_target_prev -->
<block type="variables_set">
  <field name="VAR">ema_target</field>
  <value name="VALUE">
    <block type="math_arithmetic">
      <field name="OP">ADD</field>
      <value name="A">
        <block type="math_arithmetic"><field name="OP">MULTIPLY</field>
          <value name="A"><block type="math_number"><field name="NUM">0.15</field></block></value>
          <value name="B"><block type="math_mapinput">
            <field name="input_number">34</field>
            <field name="min">0</field><field name="max">180</field>
          </block></value>
        </block>
      </value>
      <value name="B">
        <block type="math_arithmetic"><field name="OP">MULTIPLY</field>
          <value name="A"><block type="math_number"><field name="NUM">0.85</field></block></value>
          <value name="B"><variables_get>ema_target</variables_get></value>
        </block>
      </value>
    </block>
  </value>
</block>
```

See `DEEP.md` for the full soft-start + EMA recipe and tuning guidance.
