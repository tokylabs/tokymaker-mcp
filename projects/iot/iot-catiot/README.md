# IoT Cat Feeder
**Topic:** iot · **Secondary:** robotics-arm · **Complexity:** intermediate · **Author(s):** root (Adafruit user `sgabba`) · **Files:** 1

## Objective
A cloud-controlled cat-feeder/aiming rig: two servos are driven by X/Y coordinates pulled from Adafruit IO feeds, so a remote operator can steer the arm and dispense food.

## Hardware required (sensors? actuators? feeds?)
- Wi-Fi-connected Tokymaker
- 2 servos on OUT pins (X axis, Y axis) via `outservo`
- OLED screen (status + live coordinates)
- On-head NeoPixel (connection indicator)
- 1 analog `read_input` (likely a local override)

## Adafruit IO feeds used (publish/subscribe direction + datatype)
- `<aio_user>/f/x_axes` — subscribe via `iotplatform_getdata`, Number 0–100
- `<aio_user>/f/y_axes` — subscribe via `iotplatform_getdata`, Number 0–100

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_getdata` (×4), `iot_isconnected`, `outservo` (×2), `setserialrgb`, OLED `print_screen`/`screen_println`/`clear_screen`/`update_screen`, `text_join_str_num`.

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/catiot.xml` | 34 | sole program; SSID `<REDACTED_SSID>`, Adafruit user `sgabba`, feeds `x_axes`/`y_axes`. |

## MCP relevance
- Canonical "subscribe two feeds, drive two servos" pattern — minimal cloud-to-actuator mapping.
- Uses `iot_isconnected` to gate the OLED status ("no wifi" branch) — the standard connection-health UI.
- Reads each feed twice per loop (display + servo) — shows that `iotplatform_getdata` is cheap and re-callable; the firmware returns the last cached MQTT value.
- Demonstrates the Adafruit secrets pattern: a single `wifi_set` + `iotplatform_login` at the top configures everything; the Arduino generator hoists those calls into `setup()`.

## Snippet (≤30 lines)
```xml
<block type="controls_if">
  <value name="IF0"><block type="iot_isconnected"/></value>
  <statement name="DO0">
    <block type="outservo">
      <field name="output_number">23</field>
      <value name="angle">
        <block type="iotplatform_getdata"><field name="feed">x_axes</field></block>
      </value>
      <next><block type="outservo">
        <field name="output_number">26</field>
        <value name="angle">
          <block type="iotplatform_getdata"><field name="feed">y_axes</field></block>
        </value>
      </block></next>
    </block>
  </statement>
</block>
```
