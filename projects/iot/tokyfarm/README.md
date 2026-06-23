# TokyFarm (Connected Greenhouse)
**Topic:** iot · **Secondary:** sensors · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

## Objective
A "connected farm" / greenhouse controller: reads multiple analog sensors (soil moisture, light, etc.) and drives motorised outputs (fan, pump, valves) based on thresholds, with an OLED dashboard.

## Hardware required
- 5 analog inputs (`read_input` ×10 — multiple reads per cycle)
- 6 outputs via `output` PWM (likely fan, pump, valve, heater, light, mister)
- OLED
- 1 NeoPixel

## Adafruit IO feeds used
**None.** Despite the topic name and "Toky*" branding, this XML contains no `wifi_set`/`iotplatform_*` blocks — and the manifest correctly omits the `iot` hardware module. The cloud half (if any) lives in a companion sketch; this is a local controller.

## Key blocks used
`read_input` (×10), `output` (×6 PWM), `controls_if` (×9), `logic_compare` (×7), `timer_every` (×2), OLED `print_screen`/`screen_println`/`screen_setcursor`/`screen_settextsize`/`clear_screen`/`update_screen`, `text_join_str_num` (×3), `setserialrgb`.

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/tokyfarm.xml` | 80 | local-only controller — read sensors, compare, drive actuators, draw dashboard. |

## MCP relevance
- Documents an "IoT-shaped but offline" family — important counterexample: presence in the `iot/` topic folder does **not** guarantee MQTT blocks. Always check for `wifi_set` in the XML before assuming cloud features.
- The threshold-and-actuate skeleton (`read_input` → `logic_compare` → `output`) is exactly the foundation an MCP-authored program would extend with `iotplatform_publish` to upload each reading.
- Two `timer_every` blocks demonstrate splitting fast sensor reads from slower OLED refresh.

## Snippet (≤30 lines)
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_compare"><field name="OP">LT</field>
      <value name="A"><block type="read_input"><field name="input_number">34</field></block></value>
      <value name="B"><block type="math_number"><field name="NUM">30</field></block></value>
    </block>
  </value>
  <statement name="DO0">
    <block type="output">
      <field name="output_number">23</field>
      <value name="power"><block type="math_number"><field name="NUM">100</field></block></value>
    </block>
  </statement>
</block>
```
