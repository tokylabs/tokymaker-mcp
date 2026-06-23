# IoT Coffee — Deep Dive

## 1. Overview
The `iot-coffee` family bundles two artifacts. `iot-coffee.xml` (74 blocks, root) is the classroom starter that teaches "publish on a timer + react to a button". `coffee_v9.xml` (2 264 blocks, author *tracy*) is the largest IoT artifact in the corpus — a near-product firmware for a cloud-aware espresso machine with a multi-page OLED UI, audio feedback, ultrasonic water-level sensing, and three Adafruit IO feeds (`gaggia.error`, `gaggia.input`, `gaggia.temp`). The combination makes the family ideal for teaching MCP to author IoT programs that scale from "hello world" to production.

## 2. Architecture
Connection lifecycle (both variants):

1. `wifi_set("SSID","PASS")` is emitted into `setup()` (the block body is empty in `main_repeat`).
2. `iotplatform_login(user, key)` emits `mqttSetServer("io.adafruit.com",1883)`, `mqttSetUsr`, `mqttSetTopic`, `mqttStart` — all into `setup()`.
3. `iotplatform_publish(feed, data)` becomes `mqttPublish("feed", data)` inside the main loop.
4. `iotplatform_getdata(feed)` emits `mqttGetData("feed")` and adds `mqttAddSubscribe("feed")` to setup.
5. `iot_isconnected()` returns `mqttGetState()` — used to gate UI and keepalive publishes.

In `coffee_v9.xml` data flows like:
sensor (IN1 temp probe, `ultrasonic_read` water level, button/touch events) → state arrays (`static_array_set`) → OLED renderer (`screen_drawcircle`, `screen_setcursor` chains) → audio (`playnote`/`muteout` pairs) → publish to `gaggia.temp`/`gaggia.error`; subscribe to `gaggia.input` drives state transitions.

## 3. Block-by-block walkthrough (coffee_v9.xml structure)
- **Setup blocks** (hoisted by the Arduino generator): `wifi_set`, `iotplatform_login`, button/touch adds, OLED `startScreen(0x3D)`, NeoPixel `addSerialRgb`, `setHeadPort(0)` for ultrasonic.
- **Main loop** is a `main_repeat` (the 50 ms-tick forever loop). Inside:
  - 72 `controls_if` chains form the menu state machine, driven by 187 `variables_get` and 128 `variables_set` (page index, brew state, target temp, etc.).
  - 86 `static_array_set` + 150 `static_array_get` calls hold the 16-slot rolling buffers (history graph, menu cache).
  - 60 `print_screen` + 63 `screen_setcursor` + 55 `procedures_callnoreturn` render multi-page UI. There are 30 `text_join_str_num` calls to format mixed text+number strings.
  - 148 `console_print` lines emit `consolePrint(...)` for serial-port debugging.
  - 105 `math_arithmetic` operations cover PID-style temperature math.
- **Publish triggers**: a `timer_every` (`gaggia.temp` every N seconds, `gaggia.error` only when fault flag flips).
- **Subscribe consumer**: `gaggia.input` is polled inside the menu state machine and treated as a Number command code.

The starter `iot-coffee.xml` (74 blocks) collapses all of the above into a single `main_repeat` with two `timer_every` instances (one for `iotplatform_publish("test.coffee", read_input)`, one for status LED), 4 `playnote` + 2 `muteout` for a feedback chime, and one `ultrasonic_read` for water level.

## 4. Hardware wiring
- IN1 (GPIO 34) → temperature probe (analog 0–100 scale via `inRead`).
- SONAR port → ultrasonic water-tank sensor (`setHeadPort(0)`, max 200 cm).
- OUTx → heater/pump (PWM via `output` block).
- OUT (audio) → buzzer for melodies.
- Button A=0, B=1 — page navigation.
- TP1=12, TP2=14, TP3=13 — brew/cancel/menu actions.
- NeoPixel on pin 18 (on-head) or OUTx strip — heat-state indicator.
- OLED I2C @ 0x3D, 128×64 — multi-page UI.

## 5. Adafruit IO topology
| Feed | Direction | Datatype | Cadence | Purpose |
|---|---|---|---|---|
| `<aio_user>/f/gaggia.temp` | publish | Number (°C-ish) | every ~5 s (timer) | telemetry |
| `<aio_user>/f/gaggia.error` | publish | Number (error code) | event (on fault) | alerting |
| `<aio_user>/f/gaggia.input` | subscribe | Number (command id) | poll each tick | remote command |
| `<aio_user>/f/test.coffee` (starter only) | publish | Number 0–100 | every 5 s | demo upload |

## 6. Patterns demonstrated
- **Publish-on-timer**: `timer_every` wrapping `iotplatform_publish`.
- **Publish-on-event**: error code published only inside a `controls_if` branch.
- **Subscribe-as-command-bus**: a single feed `gaggia.input` carries enum-like numeric commands consumed by the menu.
- **Sensor-threshold-trigger**: temperature compared via `logic_compare` → drives `output` PWM (heater) and a publish.
- **Connection-gated UI**: `iot_isconnected` flips OLED status and LED colour.
- **Array-backed state machine**: `static_array_*` blocks store menu state and history buffers — a useful Tokymaker idiom for anything bigger than ~10 variables.

## 7. Gotchas
- **Adafruit rate limits**: free accounts cap at ~30 pubs/min. Both publish timers must aggregate, not fire faster than the limit.
- **`delayms` in melodies**: in `coffee_v9` melodies briefly block MQTT keepalives — fine for short tones (<500 ms) but avoid long delays.
- **Ultrasonic + Pixy conflict**: this family uses sonar (`setHeadPort(0)`). Adding any `pixy_*` block would call `setHeadPort(1)` and break water-level reads.
- **WiFi reconnection**: the firmware reconnects automatically once `wifi_set` is configured, but `iot_isconnected` should always gate publish calls during boot/transient drop.
- **Secrets**: `wifi_set` and `iotplatform_login` embed plaintext SSID/password/AIO key into the generated Arduino — never commit the source XML to a public repo without scrubbing those fields.

## 8. MCP authoring guidance
When adapting this family for a new appliance:
- Replace `gaggia.*` feed names with `<appliance>.temp / .error / .input` — keep the three-feed split (telemetry/alarm/command).
- Mirror the `timer_every` cadence: telemetry on a slow timer (≥5 s), error inside an `if` (event-driven), command inside the main loop.
- Always wrap publishes in `if iot_isconnected` to prevent silent buffer growth when offline.
- If the appliance has fewer UI pages, drop the `static_array_*` menu and use plain `variables_set`; arrays become worthwhile beyond ~10 distinct states.
- For secrets, surface `wifi_set` and `iotplatform_login` as templated placeholders that the user fills before flashing.

## 9. Variants table
| File | Blocks | Author | Role |
|---|---|---|---|
| `iot-coffee.xml` | 74 | root | starter — single `test.coffee` publish + chime |
| `coffee_v9.xml` | 2 264 | tracy | hero — 3-feed production firmware with full UI |

## 10. Representative XML snippet
```xml
<block type="main_repeat">
  <statement name="DO">
    <block type="timer_every">
      <field name="period">5</field><field name="period_unit">1000</field>
      <statement name="DO">
        <block type="controls_if">
          <value name="IF0"><block type="iot_isconnected"/></value>
          <statement name="DO0">
            <block type="iotplatform_publish">
              <field name="feed">gaggia.temp</field>
              <value name="data">
                <block type="read_input"><field name="input_number">34</field></block>
              </value>
            </block>
          </statement>
        </block>
      </statement>
      <next>
        <block type="controls_if">
          <value name="IF0">
            <block type="logic_compare"><field name="OP">EQ</field>
              <value name="A"><block type="iotplatform_getdata"><field name="feed">gaggia.input</field></block></value>
              <value name="B"><block type="math_number"><field name="NUM">1</field></block></value>
            </block>
          </value>
          <statement name="DO0">
            <block type="output">
              <field name="output_number">23</field>
              <value name="power"><block type="math_number"><field name="NUM">100</field></block></value>
            </block>
          </statement>
        </block>
      </next>
    </block>
  </statement>
</block>
```
