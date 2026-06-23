# IoT Fridge
**Topic:** iot · **Secondary:** audio-music · **Complexity:** intermediate · **Author(s):** root (XCJ) · **Files:** 1

## Objective
A "smart fridge" demo: a door/temperature sensor publishes its state to Adafruit IO, and a buzzer plays an alarm melody locally when the threshold trips.

## Hardware required
- Wi-Fi Tokymaker
- Analog input (door switch or temperature sensor)
- Buzzer on OUT (uses `playnote` × 6, `muteout` × 7 for melody)
- NeoPixel for state indication
- OLED

## Adafruit IO feeds used
- `<aio_user>/f/fridge` — publish (×2), Number (door state / temp). One-way uploader.

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_publish` (×2), `iot_isconnected`, `read_input`, `playnote` (×6), `muteout` (×7), `setserialrgb`, `clrserialrgb`, OLED print/println/clear/update, `controls_repeat_ext` (×2), 12× `delayms` (note: blocking).

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/xcj_fridge_2.xml` | 89 | melodic alarm + cloud upload; SSID `<REDACTED_SSID>`, user `Toky`. |

## MCP relevance
- Sensor-threshold-trigger pattern: read input → compare → publish + actuate.
- Pairs IoT publish with a tone melody (`playnote`/`muteout` pairs separated by `delayms`) — illustrates that MQTT calls coexist with blocking delays.
- Caveat: 12 `delayms` calls in the melody will pause MQTT keepalives; in production prefer `timer_every` or break the melody into shorter notes.
- Shows `clrserialrgb`/`setserialrgb` for colour-coding state alongside a publish.

## Snippet (≤30 lines)
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_compare"><field name="OP">GT</field>
      <value name="A"><block type="read_input"><field name="input_number">34</field></block></value>
      <value name="B"><block type="math_number"><field name="NUM">50</field></block></value>
    </block>
  </value>
  <statement name="DO0">
    <block type="iotplatform_publish">
      <field name="feed">fridge</field>
      <value name="data"><block type="math_number"><field name="NUM">1</field></block></value>
      <next><block type="playnote">
        <field name="output_number">27</field><field name="octave">4</field><field name="note">0</field>
      </block></next>
    </block>
  </statement>
</block>
```
