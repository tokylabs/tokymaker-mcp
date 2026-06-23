# IoT ISS Tracker
**Topic:** iot · **Secondary:** — · **Complexity:** intermediate · **Author(s):** root · **Files:** 2

## Objective
An International Space Station live tracker: pulls an MQTT feed describing the current ISS pass state (e.g., overhead / approaching / gone), updates a NeoPixel "altitude bar", swings a servo to a compass bearing, and displays the round counter on the OLED. Each pass is announced with "Hi ISS!".

## Hardware required
- Wi-Fi Tokymaker
- Servo (compass bearing pointer) — `outservo`
- 4 NeoPixels (altitude/visibility bar) — `setserialrgb` ×3-4
- OLED — status, "Round: N" counter

## Adafruit IO feeds used
- starter `iot_iss.xml`: `<aio_user>/f/test` — subscribe (×1), publish (×1), Number.
- Makezine variant `tokymaker_iss_makezine2.xml`: `<user>/f/ISS` — subscribe (×1), publish (×1), Number.

The feed is fed by an external bridge (e.g., a Node-RED flow polling the open-notify.org ISS API and pushing to Adafruit IO).

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iotplatform_getdata`, `iot_isconnected`, `outservo` (×2 in Makezine), `setserialrgb` (×3–4), `text_join_str_num` ("Round: " + counter), OLED `screen_println`/`screen_settextsize`/`print_screen`/`update_screen`/`clear_screen`, `math_change` (counter increment), `controls_if` (×2), `delayms` (×2, Makezine 5000 ms between passes), `main_repeat`.

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/iot_iss.xml` | 49 | development version on feed `test`. |
| `xml/tokymaker_iss_makezine2.xml` | 47 | Makezine-published variant on feed `ISS` with template SSID/user placeholders. |

## MCP relevance
- Demonstrates the **"third-party data → MQTT → embedded display"** pattern — the device subscribes; an external service publishes.
- Uses `text_join_str_num` to compose dynamic OLED labels ("Round: N", "Hi ISS!").
- Long `delayms(5000)` between checks — illustrates that for slow-changing feeds, plain delays are simpler than `timer_every`.
- A great template for "pull a value from the cloud once every N seconds and react".

See `DEEP.md` for the full walkthrough.

## Snippet (≤30 lines)
```xml
<block type="main_repeat">
  <statement name="DO">
    <block type="controls_if">
      <value name="IF0">
        <block type="logic_compare"><field name="OP">EQ</field>
          <value name="A"><block type="iotplatform_getdata"><field name="feed">ISS</field></block></value>
          <value name="B"><block type="math_number"><field name="NUM">1</field></block></value>
        </block>
      </value>
      <statement name="DO0">
        <block type="print_screen">
          <value name="content"><block type="text"><field name="TEXT">Hi ISS!</field></block></value>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
