# Money Cat (Maneki-neko)
**Topic:** iot · **Secondary:** robotics-arm · **Complexity:** intermediate · **Author(s):** Miguel (root account) · **Files:** 1

## Objective
A robotic Maneki-neko whose waving-arm speed/angle scales with an input value (likely "donations" or a coin counter). Three on-screen states cycle by bucket: I'm RICH! / "the more the better" / DESPERATED!

## Hardware required
- Servo (driven by `outservo` with a COS-based waveform)
- OLED (`print_screen`, `screen_println`, `screen_settextsize`, `clear_screen`, `update_screen`)
- Analog input — read implicitly via a user variable named `display`

## Adafruit IO feeds used
**None.** Despite the family being filed under `iot/`, this XML contains no `wifi_set`/`iotplatform_*` blocks. It is the actuator half of a split design — likely paired with a companion sketch that does the publishing.

## Key blocks used
`outservo`, OLED `print_screen`/`screen_println`/`screen_settextsize`/`clear_screen`/`update_screen`, `timer_every`, `procedures_defnoreturn` (×3 — `display`, `clock`, `movement`), `procedures_callnoreturn` (×3), `math_arithmetic` (×4), `math_single` (`COS`, `ABS`), `logic_compare` chains (AND/GTE/LTE/GT).

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/money-cat-miguel.xml` | 76 | three named procedures; sinusoidal arm animation. |

## MCP relevance
- Illustrates that a "family" can be the **actuator half of a split IoT design** — useful when MCP authors the companion publisher.
- `procedures_defnoreturn` pattern for organising a behaviour state machine.
- COS-driven servo waveform — reusable template for any periodic limb motion (`angle = 90 + 90·cos(clock)`).

## Snippet (≤30 lines)
```xml
<block type="procedures_defnoreturn">
  <field name="NAME">movement</field>
  <statement name="STACK">
    <block type="outservo">
      <field name="output_number">23</field>
      <value name="angle">
        <block type="math_arithmetic"><field name="OP">ADD</field>
          <value name="A"><block type="math_number"><field name="NUM">90</field></block></value>
          <value name="B"><block type="math_arithmetic"><field name="OP">MULTIPLY</field>
            <value name="A"><block type="math_number"><field name="NUM">90</field></block></value>
            <value name="B"><block type="math_single"><field name="OP">COS</field>
              <value name="NUM"><block type="variables_get"><field name="VAR">clock</field></block></value>
            </block></value>
          </block></value>
        </block>
      </value>
    </block>
  </statement>
</block>
```
