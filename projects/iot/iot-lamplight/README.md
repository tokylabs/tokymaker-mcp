# IoT Lamp Light
**Topic:** iot · **Secondary:** display-strip-led · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

## Objective
Cloud-controlled RGB lamp. A NeoPixel's on/off state and individual R/G/B channels are each driven by a dedicated Adafruit IO feed, so the lamp can be coloured and toggled remotely.

## Hardware required
- Wi-Fi Tokymaker
- NeoPixel strip / on-head LED (pin 18)
- OLED for "Connected!" / "Not Connected" status
- 3 analog inputs read locally (likely an on-device override / brightness)

## Adafruit IO feeds used (group `led.*`)
- `<user>/f/led.ledon`  — subscribe, Boolean-as-Number (on/off)
- `<user>/f/led.red`    — subscribe, Number 0–100
- `<user>/f/led.green`  — subscribe, Number 0–100
- `<user>/f/led.blue`   — subscribe, Number 0–100

(SSID and `iotplatform_login` user/key are blank in the template — fill in before flashing.)

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_getdata` (×4), `iot_isconnected`, `setserialrgb` (×2), `read_input` (×3), `timer_every`, `controls_repeat_ext` (×2), OLED `print_screen`/`clear_screen`/`update_screen`.

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/iot_lamplight.xml` | 37 | sole program. |

## MCP relevance
- Demonstrates the "one feed per channel" decomposition — trivially wires to four Adafruit IO UI sliders.
- Uses `timer_every` to decouple MQTT polling from the local read loop (non-blocking cadence).
- Shows the `iot_isconnected` → branch-on-status pattern for OLED feedback ("Connected!" vs "Not Connected").
- A clean template for any subscribe-N-numeric-feeds → drive-N-actuator-channels program.

## Snippet (≤30 lines)
```xml
<block type="timer_every">
  <field name="period">1</field><field name="period_unit">1000</field>
  <statement name="DO">
    <block type="setserialrgb">
      <field name="pin">18</field>
      <value name="red">
        <block type="iotplatform_getdata"><field name="feed">led.red</field></block>
      </value>
      <value name="green">
        <block type="iotplatform_getdata"><field name="feed">led.green</field></block>
      </value>
      <value name="blue">
        <block type="iotplatform_getdata"><field name="feed">led.blue</field></block>
      </value>
    </block>
  </statement>
</block>
```
