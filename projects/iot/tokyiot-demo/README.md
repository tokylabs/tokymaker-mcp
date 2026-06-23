# Tokymaker IoT Demo
**Topic:** iot · **Secondary:** — · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

> History: this family previously bundled three additional starter files. They were promoted to their own hero families in May 2026:
> - `mini_iot_projects_to_start.xml` → `projects/iot/mini-iot-projects-to-start/` (5-sub-project Adafruit-IO starter pack — the **canonical IoT seed** for MCP generation).
> - `iot-examples-to-start.xml` → dropped as a near-byte-identical duplicate of the above; documented there.
> - `mini-projects-to-start-5.xml` → `projects/educational/mini-projects-to-start/` (had **zero IoT blocks**; was an educational-basics sampler).

## Objective
A compact 40-block IoT dashboard example: publishes four sensor channels (humidity ×2, temp, photocell, battery) and subscribes to one `actuator.onoff` feed to drive an `output` (e.g., a fan or lamp). It is the smallest IoT program in the corpus that demonstrates the full **publish + subscribe + actuate** loop, and is the recommended starting point for MCP-generated IoT derivatives that need both directions.

## Hardware required
- Wi-Fi Tokymaker
- Analog inputs (humidity, temperature, photocell, battery sensors)
- 1 actuator on OUT1 (`output` — e.g., fan PWM or relay)
- Ultrasonic on the SONAR port (`ultrasonic_read`)

## Adafruit IO feeds used
- `<user>/f/sensors.humidity` — publish (×2)
- `<user>/f/sensors.temp` — publish
- `<user>/f/sensors.photocell` — publish
- `<user>/f/sensors.bat` — publish
- `<user>/f/actuator.onoff` — subscribe (×2)

> Note: the shipped file has blank SSID/user fields — `iotplatform_login` with empty user/key is a no-op but still emits `mqttStart`; the device will try and fail to connect repeatedly. Must be edited before flashing.

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iotplatform_getdata`, `iot_isconnected`, `read_input`, `output`, `ultrasonic_read`.

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/tokyiot_demo.xml` | 40 | compact dashboard — 4 publish feeds + 1 subscribe-driven `output`. |

## MCP relevance
- The **smallest** publish+subscribe combo in the corpus — best seed when the user wants a complete dashboard control loop in minimal blocks.
- Demonstrates the dotted-feed convention (`sensors.<name>`, `actuator.<name>`) used in every IoT family.
- Pair with `projects/iot/mini-iot-projects-to-start/` for the broader idiom catalogue, and with `projects/iot/iot-coffee/` for a complex variant.

See `DEEP.md` for the full block-by-block walkthrough.

## Snippet (≤30 lines)
```xml
<block type="main_repeat">
  <statement name="DO">
    <block type="controls_if">
      <value name="IF0"><block type="iot_isconnected"/></value>
      <statement name="DO0">
        <block type="iotplatform_publish">
          <field name="feed">sensors.humidity</field>
          <value name="data"><block type="read_input"><field name="input_number">34</field></block></value>
        </block>
      </statement>
    </block>
    <next><block type="controls_if">
      <value name="IF0">
        <block type="logic_compare"><field name="OP">EQ</field>
          <value name="A"><block type="iotplatform_getdata"><field name="feed">actuator.onoff</field></block></value>
          <value name="B"><block type="math_number"><field name="NUM">1</field></block></value>
        </block>
      </value>
      <statement name="DO0">
        <block type="output">
          <field name="output_number">23</field>
          <value name="power"><block type="math_number"><field name="NUM">100</field></block></value>
        </block>
      </statement>
    </block></next>
  </statement>
</block>
```
