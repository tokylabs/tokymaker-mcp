# IoT Umbrella
**Topic:** iot · **Secondary:** sensors · **Complexity:** intermediate · **Author(s):** root (Adafruit user `bramtor`) · **Files:** 1

## Objective
A "smart umbrella stand": polls a rain-likelihood feed from Adafruit IO and signals the user via a servo flag, NeoPixel colour, and an OLED message.

## Hardware required
- Wi-Fi Tokymaker
- Servo (raise/lower the umbrella flag) — 2 `outservo` calls
- NeoPixel (colour-coded rain risk)
- OLED

## Adafruit IO feeds used
- `<aio_user>/f/umbrella.rain` — subscribe (×2), Number (rain probability 0–100).

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_getdata` (×2), `iot_isconnected`, `outservo` (×2), `setserialrgb` (×2), `timer_every`, OLED print/clear/update, `controls_if` (×3), `logic_compare` (×2).

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/iot_umbrella.xml` | 36 | polls rain feed periodically. SSID `bramtor`, user `bramtor`. |

## MCP relevance
- Classic "subscribe-and-actuate" weather-aware artifact — one numeric feed maps to colour + servo angle.
- `timer_every` polling cadence keeps the MQTT pull off the tight main loop.
- Reads the same feed twice per tick — note Adafruit-IO rate limit (~30/min on free tier): the two `iotplatform_getdata` calls return cached MQTT state, not separate fetches, so this is safe.

## Snippet (≤30 lines)
```xml
<block type="timer_every">
  <field name="period">5</field><field name="period_unit">1000</field>
  <statement name="DO">
    <block type="outservo">
      <field name="output_number">23</field>
      <value name="angle">
        <block type="iotplatform_getdata"><field name="feed">umbrella.rain</field></block>
      </value>
      <next><block type="setserialrgb">
        <field name="pin">18</field>
        <value name="red">
          <block type="iotplatform_getdata"><field name="feed">umbrella.rain</field></block>
        </value>
        <value name="green"><block type="math_number"><field name="NUM">0</field></block></value>
        <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
      </block></next>
    </block>
  </statement>
</block>
```
