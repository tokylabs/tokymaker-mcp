# Mini IoT Projects to Start
**Topic:** iot · **Secondary:** display, neopixel, servo · **Complexity:** intermediate · **Author(s):** iot · **Files:** 1 (5 sub-projects)

## Objective
The canonical Adafruit-IO starter pack: a `wifi_set` + `iotplatform_login` header followed by **five `main_repeat` sub-projects** (one enabled, four disabled). Together they exhaust the Tokymaker IoT block set — publish-on-timer, subscribe-and-display, subscribe-and-actuate (logic gate), slider-as-servo-setpoint, and a five-channel multi-input logger. Every IoT block in the firmware (`wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iotplatform_getdata`, `iot_isconnected`, `timer_every`) appears here at least once.

> Original location: `projects/iot/tokyiot-demo/xml/mini_iot_projects_to_start.xml`. A near-identical sibling `iot-examples-to-start.xml` (md5 `cf23f56a...`) was dropped — see "Duplicates" below.

## Hardware required
- Wi-Fi Tokymaker (a TokyIoT board).
- Analog inputs IN1..IN5 (`read_input` pins 34/33/32/39/35) — used across sub-projects #1 and #5.
- On-head NeoPixel on pin 18 (single pixel, index 1) — every sub-project uses it as a connection-state indicator (green = MQTT connected, red = not). *(Audit-corrected fact: the on-head left/right LEDs are plain GPIO 4/15; the NeoPixel on pin 18 is the separate addressable one all five snippets use.)*
- OLED 128×64 (I2C 0x3D) — sub-projects #2, #3.
- Standard servo on OUT1 (pin 23) — sub-project #4.

## Adafruit IO feeds used
All feeds live in a single group `sensors.*`:
- `sensors.light` — publish, Number (sub-project #1, IN1).
- `sensors.rotation` — publish, Number (sub-project #1, IN3).
- `sensors.button` — subscribe, Number 0/1 (sub-projects #2 and #3). Drive from an ON/OFF block on the Adafruit dashboard.
- `sensors.slider` — subscribe, Number 0..180 (sub-project #4). Drive from a slider block on the dashboard.
- `sensors.in1`..`sensors.in5` — publish, Number (sub-project #5, IN1..IN5 fan-out).

All `wifi_set` SSID/password and `iotplatform_login` user/key fields are template placeholders — must be edited before flashing.

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_publish` (×7), `iotplatform_getdata` (×3), `iot_isconnected` (×5), `timer_every` (×2), `read_input` (×7), `outservo`, `setserialrgb` (×10), `controls_if` (×8 with `mutation else="1"` for the connection-state branch), `logic_compare`, `print_screen`, `update_screen`, `clear_screen`, `text_join_str_num`, `delayms`.

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/mini-iot-projects-to-start.xml` | 109 (5 sub-projects: 1 enabled, 4 disabled) | canonical starter pack with shared `wifi_set` + `iotplatform_login` header. |

### Duplicates dropped
- `iot-examples-to-start.xml` (md5 `cf23f56afb324b9eb16fcb7fe117ac76`, 109 blocks) was a near-byte-identical sibling that lived in `projects/iot/tokyiot-demo/xml/`. Diff vs canonical: (1) the first sub-project was marked `disabled="true"` instead of enabled; (2) one publish period was `4` instead of `5` (seconds); (3) one comment-box height was `427.99…` instead of `427`. Functionally identical and dropped.

## MCP relevance
- **The seed prompt for any Tokymaker IoT generation request.** Every IoT idiom is represented in <120 blocks.
- Sub-project quick-pick:
  - User wants "publish a sensor on a schedule" → §1 (timer-gated publish of multiple feeds).
  - User wants "show the value of an Adafruit feed on the OLED" → §2.
  - User wants "if the dashboard switch is ON show a message" → §3 (subscribe-and-actuate pattern, OLED variant).
  - User wants "slider on dashboard controls a servo" → §4.
  - User wants "log five analog inputs to five separate feeds" → §5.
- Every snippet wraps its body in the canonical **connection-gated render** pattern (`iot_isconnected` if/else flips the on-head NeoPixel green vs red) — clone this guard into any new IoT program.

See `DEEP.md` for the per-sub-project walkthrough, pattern cross-references, and gotchas.

## Snippet (≤30 lines) — sub-project #1: connection-gated timer-publish (enabled)
```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="controls_if"><mutation else="1"/>
      <value name="IF0"><block type="iot_isconnected"/></value>
      <statement name="DO0"><!-- on-head NeoPixel green --></statement>
      <statement name="ELSE"><!-- on-head NeoPixel red --></statement>
      <next>
        <block type="controls_if">
          <value name="IF0">
            <block type="timer_every"><field name="period">5</field><field name="unit">1000</field></block>
          </value>
          <statement name="DO0">
            <block type="iotplatform_publish">
              <field name="feed">sensors.light</field>
              <value name="data"><block type="read_input"><field name="input_number">34</field></block></value>
            </block>
          </statement>
        </block>
      </next>
    </block>
  </statement>
</block>
```
