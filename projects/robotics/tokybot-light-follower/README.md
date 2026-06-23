# tokybot-light-follower
**Topic:** robotics-wheels · **Secondary:** sensors · **Complexity:** basic · **Author(s):** root · **Files:** 1

## Objective
Minimum-viable light-seeking robot: two LDR (light-dependent resistor) inputs steer two continuous-rotation servos via a direct map. Each wheel speed is proportional to the LDR opposite it, so the robot turns toward the brighter side. OLED prints both raw values for debugging.

## Hardware required
- Tokymaker board with OLED 0x3D
- 2 continuous-rotation servos (or wheels driven via servos in linear-speed mode)
- 2 LDRs (light sensors) on analog inputs

## Mechanical config
- Left wheel servo on **OUT1=23**; right wheel servo on **OUT2=26**.
- LDRs on **IN2=33** (left side) and **IN1=34** (right side).
- Cross-mapping: left LDR (IN2) drives left wheel (OUT1) so brighter-on-left → faster left wheel → robot turns *toward* the light.
- No dotDrv shield; no buzzer, no buttons, no sensors beyond the LDRs.

## Key blocks used
`main_repeat`, `outservo`, `math_map`, `read_input`, `clear_screen`, `print_screen`, `screen_println`, `text_join_str_num`, `update_screen`.

## Files in this family

| File | Author | Blocks | Notes |
|---|---|---|---|
| `tokybot_light_follower.xml` | root | 21 | Single file; uses Spanish OLED labels (`IZQ:` = left, `DCH:` = right) |

## MCP relevance
Reference for the simplest stimulus-response wheeled robot pattern:
- Two analog inputs → two `math_map` → two `outservo` calls.
- Cross-coupling (left input → right wheel or vice versa) flips between "follow" and "avoid" behavior.
- OLED two-line readout via `print_screen` + `screen_println` for live debugging.

No control loop, no PID, no calibration — useful as a starter template the MCP can hand to a user asking for "a robot that follows light" or "a Braitenberg vehicle".

## Snippet
The complete program:
```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="outservo">
      <field name="output_number">23</field>           <!-- OUT1 left wheel -->
      <value name="angle"><block type="math_map">
        <field name="f_min">0</field><field name="f_max">100</field>
        <field name="t_min">50</field><field name="t_max">140</field>
        <value name="value"><block type="read_input">
          <field name="input_number">33</field>        <!-- IN2 left LDR -->
        </block></value>
      </block></value>
      <next><block type="outservo">
        <field name="output_number">26</field>         <!-- OUT2 right wheel -->
        <value name="angle"><block type="math_map">
          <field name="f_min">0</field><field name="f_max">100</field>
          <field name="t_min">140</field><field name="t_max">40</field>
          <value name="value"><block type="read_input">
            <field name="input_number">34</field>      <!-- IN1 right LDR -->
          </block></value>
        </block></value>
        <!-- ...then clear_screen, print "IZQ:" + value, "DCH:" + value, update_screen -->
      </block></next>
    </block>
  </statement>
</block>
```

Note the opposed mapping ranges (50..140 vs 140..40) — that reverses one wheel so the two servos rotate the chassis forward when both LDRs read 50.
