# IoT Tim (sensor uploader)
**Topic:** iot · **Secondary:** display-strip-led · **Complexity:** basic · **Author(s):** root · **Files:** 1

## Objective
A minimal "sensor → cloud" uploader. A single analog input (IN1) is published to Adafruit IO once per second, and a NeoPixel mirrors a connection-OK indicator.

## Hardware required
- Wi-Fi Tokymaker
- 1 analog input (IN1)
- NeoPixel (status)

## Adafruit IO feeds used
- `<aio_user>/f/Tim` — publish, Number 0–100 (raw `read_input` value).

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iot_isconnected`, `read_input`, `setserialrgb`, `timer_every`, `controls_if` (×2), `main_repeat`.

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/tim.xml` | 14 | smallest IoT example in the corpus — the "hello world" of MQTT publish. SSID `TokyLabs`, user `Toky`. |

## MCP relevance
- The minimal publish-on-interval pattern: `timer_every` wraps `iotplatform_publish(read_input)`.
- `iot_isconnected` drives the NeoPixel — canonical link-status LED.
- Ideal starting template when generating any new "publish-this-sensor-every-N-seconds" program.

## Snippet (≤30 lines)
```xml
<block type="main_repeat">
  <statement name="DO">
    <block type="timer_every">
      <field name="period">1</field><field name="period_unit">1000</field>
      <statement name="DO">
        <block type="iotplatform_publish">
          <field name="feed">Tim</field>
          <value name="data">
            <block type="read_input"><field name="input_number">34</field></block>
          </value>
        </block>
      </statement>
      <next>
        <block type="controls_if">
          <value name="IF0"><block type="iot_isconnected"/></value>
          <statement name="DO0">
            <block type="setserialrgb">
              <field name="pin">18</field>
              <value name="red"><block type="math_number"><field name="NUM">0</field></block></value>
              <value name="green"><block type="math_number"><field name="NUM">100</field></block></value>
              <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
            </block>
          </statement>
        </block>
      </next>
    </block>
  </statement>
</block>
```
