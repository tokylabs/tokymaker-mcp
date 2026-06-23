# IoT ISS Tracker — Deep Dive

## 1. Overview
A small-but-illustrative family that uses Adafruit IO as a bridge between a public web API (open-notify.org ISS pass times) and a Tokymaker. The board does not call the API directly — instead, an external bridge (cloud function or Node-RED) polls the ISS API and writes a single Number value to one Adafruit feed, which the Tokymaker subscribes to. This decoupling is the lesson: any data the firmware can't fetch natively can still be consumed by reducing it to one number on a feed.

## 2. Architecture
Lifecycle:
1. `wifi_set` + `iotplatform_login` hoisted into `setup()`.
2. `iotplatform_getdata("ISS")` (or `test`) inside `main_repeat` returns the latest cached value.
3. A 5-second `delayms` between iterations gives the MQTT subscription time to refresh.
4. The numeric value (e.g., 0/1/2 for "not visible / approaching / overhead") drives an `outservo` (compass), a NeoPixel altitude bar (`setserialrgb` ×3–4), and an OLED label assembled with `text_join_str_num` ("Round: " + counter).
5. `math_change` increments the local counter once per pass; `iotplatform_publish` echoes the pass count back to the feed (handy for cloud dashboards).

## 3. Block-by-block walkthrough
- Top-level: a single `main_repeat`.
- Inside, two `controls_if` chains:
  - **If `iotplatform_getdata(feed) == 1`** → print "Hi ISS!", increment the round counter, set the NeoPixel bar to green/bright, swing the servo to 100°.
  - **Else** → set the bar dim, servo to neutral.
- `text_join_str_num("Round: ", counter)` produces a String the OLED can render.
- 21 `math_number` blocks supply the angle/colour constants — many are duplicated NeoPixel index/colour triples.
- `delayms(5000)` at the end of the loop body keeps the cadence low.

The Makezine variant adds a second `outservo` (a second-axis pointer) and shifts the SSID/user to template placeholders so it can be flashed verbatim.

## 4. Hardware wiring
- OUT1/OUT2 (GPIO 23 / 26) → servos (compass / altitude pointer).
- OUT3 (GPIO 25) or on-head pin 18 → NeoPixel bar.
- OLED I2C 0x3D — text display.
- No analog input is actually used (some `math_number` slots look like input pins but are NeoPixel indices).

## 5. Adafruit IO topology
| Feed | Direction | Datatype | Cadence |
|---|---|---|---|
| `<user>/f/ISS` (or `test`) | subscribe + publish-echo | Number (state code or counter) | external publisher every ~30 s; device polls every 5 s |

External service writes the feed; the device reads, displays, and echoes.

## 6. Patterns demonstrated
- **External-bridge pattern**: Tokymaker consumes a derived value, not raw API JSON.
- **Single-number-protocol**: one feed encodes the full state via small integers — easy to extend with more buckets.
- **delay-based polling**: `delayms(5000)` is simpler than `timer_every` for slow feeds and is acceptable because the program has no time-critical work.
- **Counter echo**: `iotplatform_publish` of a locally-incremented value lets cloud dashboards graph passes.

## 7. Gotchas
- The 5-second `delayms` blocks MQTT keepalives but is well under the Adafruit IO 60-second ping window — safe.
- If MCP authors a variant that swaps `delayms(5000)` for `timer_every`, the `math_change` counter has to live outside the timer (timers re-enter, but in Tokymaker firmware the variable persists in `setups_` scope, so this works).
- The Makezine template ships with `Your wifi name` / `your user` — must be edited before flashing.
- Echoing the counter back to the same feed used for subscribe causes Adafruit IO to also serve that echo to subscribers — fine for a single device but can create a feedback loop with two clients.

## 8. MCP authoring guidance
- This is the right template whenever the data source is an external web API. Always assume a bridge service exists; do not generate HTTPS-fetch blocks (Tokymaker firmware lacks that).
- Reduce complex API state to a single Number (or a few feeds per dimension); the device then runs a `controls_if` ladder.
- Use `text_join_str_num` for any dynamic OLED label that mixes prefix + value.

## 9. Variants table
| File | Blocks | Role |
|---|---|---|
| `iot_iss.xml` | 49 | dev version on feed `test`. |
| `tokymaker_iss_makezine2.xml` | 47 | publishable variant; template secrets; two-servo display. |

## 10. Representative XML snippet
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
        <block type="math_change">
          <field name="VAR">round</field>
          <value name="DELTA"><block type="math_number"><field name="NUM">1</field></block></value>
          <next><block type="print_screen">
            <value name="content">
              <block type="text_join_str_num">
                <value name="A"><block type="text"><field name="TEXT">Round: </field></block></value>
                <value name="B"><block type="variables_get"><field name="VAR">round</field></block></value>
              </block>
            </value>
            <next><block type="outservo">
              <field name="output_number">23</field>
              <value name="angle"><block type="math_number"><field name="NUM">100</field></block></value>
              <next><block type="iotplatform_publish">
                <field name="feed">ISS</field>
                <value name="data"><block type="variables_get"><field name="VAR">round</field></block></value>
              </block></next>
            </block></next>
          </block></next>
        </block>
      </statement>
    </block>
    <next><block type="delayms">
      <value name="DELAY"><block type="math_number"><field name="NUM">5000</field></block></value>
    </block></next>
  </statement>
</block>
```
