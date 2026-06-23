# Tokymaker IoT Demo — Deep Dive

> **History note (May 2026).** This family previously bundled three other starter files. Two have been promoted to their own hero families; one was a near-byte-identical duplicate and was dropped:
> - `mini_iot_projects_to_start.xml` (109 blocks, 5 sub-projects) → relocated to `projects/iot/mini-iot-projects-to-start/`. That is now the **canonical Adafruit-IO starter pack** and the primary IoT seed for MCP generation.
> - `iot-examples-to-start.xml` (109 blocks) → dropped as a near-byte-identical duplicate of the above (the diff was three cosmetic/trivial fields). Audit notes preserved in the new family's manifest.
> - `mini-projects-to-start-5.xml` (126 blocks) → relocated to `projects/educational/mini-projects-to-start/`. It contained **zero IoT blocks**; correct topic is `educational-basics`.
>
> The rest of this DEEP describes only the file that remains here: `tokyiot_demo.xml` (40 blocks).

## 1. Overview
`tokyiot_demo.xml` is the smallest **complete publish + subscribe + actuate** Tokymaker IoT example in the corpus — 40 blocks total. It publishes four sensor feeds and subscribes to one `actuator.onoff` feed that drives an `output`. Use this as the seed when an MCP user asks for "a full IoT dashboard control loop" in minimal form.

## 2. Architecture
A single dashboard scenario inside one `main_repeat`: publish humidity/temp/photocell/battery telemetry, and react to one subscribed `actuator.onoff` feed by driving `output` (e.g., a fan).

## 3. Block-by-block walkthrough (`tokyiot_demo.xml`)
- **Setup hoists**: `wifi_set` (blank SSID), `iotplatform_login` (blank user/key), `startScreen(0x3D)` if OLED used.
- One `main_repeat` containing:
  - `controls_if(iot_isconnected)` guard around the publish chain.
  - Four `iotplatform_publish` calls (humidity ×2, temp, photocell, battery) wired to `read_input(IN)` and one `ultrasonic_read`.
  - A second `controls_if(logic_compare(iotplatform_getdata("actuator.onoff") EQ 1))` that drives `output(pin=23, power=…)`.
- No `timer_every` — publishes are gated only by the main loop tick. **A future MCP derivative must add one** to stay under Adafruit free-tier limits.

## 4. Hardware wiring
- IN1..IN5 (GPIO 34/33/32/39/35) → analog sensors.
- Buttons A/B (GPIO 0/1) → digital commands.
- OUT1/OUT3 → PWM outputs (lamp/fan in `tokyiot_demo`).
- OUT1 (GPIO 23) → servo in some demos.
- OUT (audio) → buzzer for `playtone`.
- Pin 18 → on-head NeoPixel (status).
- An additional NeoPixel strip on OUTx (`addSerialRgb(pin, 10)`).
- OLED I2C 0x3D.
- SONAR port → ultrasonic (`tokyiot_demo` only).

## 5. Adafruit IO topology
| File | Feed | Direction | Datatype |
|---|---|---|---|
| `tokyiot_demo` | `sensors.humidity` | publish (×2) | Number 0–100 |
| `tokyiot_demo` | `sensors.temp` | publish | Number 0–100 |
| `tokyiot_demo` | `sensors.photocell` | publish | Number 0–100 |
| `tokyiot_demo` | `sensors.bat` | publish | Number 0–100 |
| `tokyiot_demo` | `actuator.onoff` | subscribe (×2) | Number 0/1 |

> For the starter-pack feeds (`sensors.light`, `sensors.rotation`, `sensors.button`, `sensors.slider`, `sensors.in1..in5`), see `projects/iot/mini-iot-projects-to-start/DEEP.md`.

Note the dotted feed-name convention `<group>.<channel>` — Adafruit IO treats `.` as a sub-feed delimiter and renders nested dashboards accordingly.

## 6. Patterns demonstrated
- **Every IoT block at least once** — use this family to discover canonical XML shapes when generating new programs.
- **Publish-on-every-tick (no timer)** — minimal cadence wrapper, acceptable for tutorials but exceeds Adafruit IO free-tier limits in production.
- **Roundtrip echo on one feed** — publish, then `iotplatform_getdata` of the same feed inside the same loop.
- **Per-input-per-feed mapping** — `sensors.in1..in5` model for multi-channel loggers.
- **Subscribe-as-actuator-bus** — `actuator.onoff` drives `output`/`outservo` directly.

## 7. Gotchas
- **Free-tier rate limits**: 5 publishes per tick (~50 ms loop) far exceeds Adafruit's ~30/min. Always add `timer_every ≥2 s` in MCP-generated derivatives.
- **`tokyiot_demo` has blank SSID/user** — `iotplatform_login` with empty user/key is a no-op but still emits `mqttStart`; the device will try and fail to connect repeatedly. Must be edited before flashing.
- **Buffer drift**: publishing on every tick can saturate the MQTT outbound queue if Wi-Fi flaps; gate with `iot_isconnected`.
- **`ultrasonic_read` in `tokyiot_demo` locks the sonar port** — incompatible with Pixy if an MCP-generated extension adds vision.

## 8. MCP authoring guidance
- Use **this file (40 blocks)** as the primary seed when the user wants a complete publish-and-actuate dashboard in minimal form.
- For richer per-idiom examples (publish-on-timer, subscribe-and-display, slider-to-servo, multi-channel logger), seed from `projects/iot/mini-iot-projects-to-start/` instead.
- Prefer the dotted feed convention (`sensors.<name>`, `actuator.<name>`) — Adafruit IO auto-groups them.
- Always wrap publishes in `iot_isconnected` and add a `timer_every` ≥2 seconds before generating code.
- Surface SSID/USER/KEY as templated placeholders for the user to fill.

## 9. Variants table
| File | Blocks | Role | Has IoT? |
|---|---|---|---|
| `tokyiot_demo.xml` | 40 | compact dashboard (humidity/temp + actuator) | yes |

## 10. Representative XML snippet
```xml
<block type="main_repeat">
  <statement name="DO">
    <block type="controls_if">
      <value name="IF0"><block type="iot_isconnected"/></value>
      <statement name="DO0">
        <block type="iotplatform_publish">
          <field name="feed">sensors.light</field>
          <value name="data"><block type="read_input"><field name="input_number">34</field></block></value>
          <next><block type="iotplatform_publish">
            <field name="feed">sensors.rotation</field>
            <value name="data"><block type="read_input"><field name="input_number">33</field></block></value>
            <next><block type="iotplatform_publish">
              <field name="feed">sensors.slider</field>
              <value name="data"><block type="read_input"><field name="input_number">32</field></block></value>
            </block></next>
          </block></next>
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
