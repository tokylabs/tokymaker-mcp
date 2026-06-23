# Tokymaker — Hardware Map

This is the complete hardware reference for the Tokymaker corpus. Every constant below is grounded in `blockly/blocks/user_public.js` (mirrored in `block-dictionary.md` / `blocks.json`) or in the empirical XML programs catalogued under `projects/MANIFEST.json`. Anything unverified is flagged `(unverified — TODO confirm)`.

---

## 1. Tokymaker board overview

- ESP32 core (Arduino target).
- **5 multipurpose inputs** IN1..IN5 — analog/digital, reported as 0..100.
- **5 multipurpose outputs** OUT1..OUT5 — PWM, servo, and tone capable (each pin can do all three, but only one role at a time).
- **2 onboard buttons** A and B (also reused as logical pins 0 and 1).
- **3 capacitive touchpads** TP1, TP2, TP3.
- **128×64 OLED** over I2C at address **0x3D**.
- **2 on-head built-in LEDs** (Left=GPIO 4, Right=GPIO 15) — plain GPIO, **not** NeoPixels.
- **1 on-head addressable NeoPixel** on GPIO 18 (single LED, separate from the built-ins above).
- Up to **4 external NeoPixel strips**, ≤ 256 LEDs each, on any free OUT pin.
- **WiFi** — used for MQTT to Adafruit IO and (in the browser target) for AR-IoT.
- **BLE** — Tokymaker gamepad and Tokymaker Web App typed bridge.
- **Optional dotDrv motor shield** on OUT5 → 4 motors + 8 servos.

## 2. Pin map (from `blockly/blocks/user_public.js`)

| Logical | GPIO | Capabilities | Common uses observed |
|---|---|---|---|
| IN1 | 34 | analog/digital read (0..100) | dominant analog input — 45 of 80 families |
| IN2 | 33 | analog/digital read | 22 families — slider/pot, switch |
| IN3 | 32 | analog/digital read | 23 families — slider/pot |
| IN4 | 39 | analog/digital read | 8 families — secondary slider |
| IN5 | 35 | analog/digital read | 7 families — least used |
| OUT1 | 23 | PWM, servo, tone | dominant NeoPixel strip — 47 families; multiplexed with `playnote` in audio-heavy games (see §14) |
| OUT2 | 26 | PWM, servo, tone | 27 families — buzzers, secondary strip, M2 region |
| OUT3 | 25 | PWM, servo, tone | 20 families — servo / strip |
| OUT4 | 5  | PWM, servo, tone | 16 families — Ottoky right-foot servo, etc. |
| OUT5 | 27 | PWM, servo, tone *or* dotDrv shield | 9 families direct (the rest go through dotDrv on this pin) |
| Button A | 0 | digital | 18 families |
| Button B | 1 | digital | 18 families |
| TP1 | 12 | touch | 27 families (most-used touchpad) |
| TP2 | 14 | touch | 15 families |
| TP3 | 13 | touch | 20 families |
| SONAR | 201 (virtual) | distance 0..200 cm | head port mode 0 |
| On-head NeoPixel | 18 | single NeoPixel | 36 families (status LED, idx 1 in games) |
| OLED | I2C 0x3D | 128×64 display | universal |
| Pixy2 | I2C 0x50 + addrLast (default **0x54**) | camera on head port | head port mode 1 |
| dotDrv M1..M4 | logical 60..63 | DC motors via OUT5 | through `dotMotor*` helpers |
| dotDrv S1..S8 | logical 60..67 | servos via OUT5 | through `dotServoSet` |
| BLE gamepad buttons | A=0, B=1, UP=2, DOWN=3, LEFT=4, RIGHT=5 | BLE | |
| BLE gamepad slots 0..2 | SliderA=0, SliderB=1, (slot 2 unused by gamepad) | BLE 0..255 | **same 3 storage slots** used by `webApp_receive` and AI-agent actuator writes — see §8 and §15 |

All GPIO numbers above are verified against `block-dictionary.md` §"Board and Pin Map" and the empirical XML field counts in `projects/MANIFEST.json`.

## 3. dotDrv motor shield

- Mounts on **OUT5** (GPIO 27). Communication is **half-duplex UART at 115200 8N1** over that pin (not I²C); the firmware framing is a 2-byte packet `0xE<check> <cmd:4 idx:4> <data>` where M1..M4 are dotDrv idx 0..3 (cmd 0x4/0x5 for direction/speed) and S1..S8 are idx 0..7 (cmd 0x6/0x7). After `dotdrv_init` runs, do not also drive OUT5 directly with `output`/`outservo`/`playnote`.
- **M1..M4 motors** → logical IDs **60..63** dispatched via the `output` (PWM) and `outputState` (direction) blocks. Generator emits `dotMotorSpeed(pin-60, power)` / `dotMotorDirection(pin-60, state)`.
- **S1..S8 servos** → logical IDs **60..67** dispatched via the `outservo` block. Generator emits `dotServoSet(pin-60, angle)`.
- `dotdrv_init` parameters: `battery` ∈ {1 = 1S/3.7 V, 2 = 2S/7.4 V, 3 = 3S/12 V}, `port` = OUT5.
- `output` block: values **< 60** route to native `outWrite`; values **≥ 60** route to dotDrv. So in the dropdown `M1` is encoded as 60, `M2` as 61, etc. **This is a *dispatch* threshold in the Arduino generator (`robot.js:150`), not a PWM-value threshold** — there is no firmware-side deadband or motor-stop band at 60. `outWrite(pin, 0)` is true zero PWM and `outWrite(pin, 50)` is 50% duty, linearly (verified from firmware: gen_device.cpp:399).
- **Critical caveat — shared IDs 60..63 are a generator-side logical-numbering overlap, not a firmware port conflict.** `output(60)` writes to **M1** and `outservo(60)` writes to **S1**. They are routed through different generator APIs (`dotMotor*` vs `dotServoSet`) but reach the **same four physical motor-shield ports**. Treat M1/S1, M2/S2, M3/S3, M4/S4 as **the same physical port viewed through two APIs**. Mixing them on the same port in one program is a footgun.
- Empirical: 16 families use IDs 60..63 with `output`, plus 13 with `outservo` (some overlap on ottoky-arm, grua, tokypet, tokytank, ottoky-eyes). S5..S8 (IDs 64..67) are used by ottoky-eyes, grua, tokypet, tokytank, linefollower, self-driving-porche, aes-arm.

## 4. Head port mutex

- `setHeadPort(0)` = ultrasonic sonar (default; injected by `ultrasonic_read` and by `math_mapinput` with the SONAR source); calls `HeadSnoic.init()` on the head-port trig/echo pins.
- `setHeadPort(1)` = Pixy2 over I2C (injected by `pixy_init`). **Note: in firmware this branch is a no-op** (verified from firmware: gen_device.cpp:174-182) — it simply leaves the head-port pins free for the Pixy I²C driver. The "mutex" with sonar is **purely cooperative**: they share head-port pins but firmware does not actively switch modes.
- **Sonar and Pixy cannot be used in the same program.** They share the head port physically; nothing in firmware enforces it, so the discipline must come from the program author.
- Pixy I2C address: **user-passed** as `0x50 + addrLast` (the Arduino generator computes the address from the `addrLast` dropdown on `pixy_init`). Default `addrLast = 4` → 0x54; all Pixy projects in the corpus happen to use this default, but it is not hardcoded.
- Sonar max range: the `math_mapinput` SONAR template caps at **200 cm**, while the firmware's `Time_out=12000 µs` (verified from firmware: sensors.cpp:533) yields a hardware-side soft cap of ~207 cm. Treat 200 cm as the mapped ceiling; raw `getHeadDistance()` can return up to ~207.

## 5. NeoPixel

- **On-head addressable NeoPixel: GPIO 18.** Length is forced to 1 by the generator (any `setserialrgb` with `pin=18` clamps `ledNum=1` and `index=1`). Treat the on-head NeoPixel as a single status pixel — most games use it as a "user heartbeat" indicator.
- **Separate from the on-head NeoPixel, the board has two plain-GPIO built-in head LEDs** — Left=GPIO 4 and Right=GPIO 15. These are **not** NeoPixels; they are driven as ordinary digital outputs and are independent of `setserialrgb`.
- **External strips: any free OUT pin** (OUT1..OUT5). Max 4 physical strips, ≤ 256 LEDs each, set via `addSerialRgb(pin, ledNum)` injected at setup.
- **`updateserialrgb` mode stickiness.** By default `setserialrgb` auto-flushes (`serialRgbSetUpdateMode(1)` implicit). The moment `updateserialrgb` appears anywhere in the program, the generator emits `serialRgbSetUpdateMode(0)` — auto-flush is **permanently disabled** for the strip on that pin. From then on, every `setserialrgb` requires a paired `updateserialrgb` or the LEDs will not refresh. Programs that mix the two styles will have phantom writes.
- `clrserialrgb(pin)` clears the whole strip on that pin (`clrSerialRgb`).

## 6. OLED display

- I2C address **0x3D**, 128×64 monochrome. Init is implicit — any `screen_*` block injects `startScreen(0x3D)` in `setup_post`.
- All draw operations are **buffered**. The canonical frame loop is:
  1. `clear_screen` → `screenClr()`
  2. cursor / text-size / draw primitives
  3. `print_screen` / `println` → `screenPrint(...)` / `screenEnter()`
  4. **`update_screen` → `screenUpdate()`** to flush
- Text setup: `screen_setcursor(x,y)` (x∈1..128, y∈1..64) then `screen_settextsize(1|2|3)`.
- Primitives: `screen_drawPixel`, `screen_drawline`, `screen_drawcircle`, `screen_fillcircle`, `screen_paint_image` (`face_set(type)` — preset faces from `face.h`).
- The global 8×8 `g_Matrix` (firmware-side data structure used by `matrix_set_one`/`matrix_set_all`/`matrix_get`) is **separate from** `screen_draw_matrix8`. `screen_draw_matrix8` is a standalone OLED renderer with its own inline 8×16 checkbox grid that emits `face_drawMatrixRow(type, size, row, bitmask)` per row — **it does not read `g_Matrix`** (verified from firmware: robot.js:444-476 vs gen_device.cpp:291).

## 7. Audio

- Tone-capable on **any OUT pin** via:
  - `playnote(pin, octave, note)` → `outNote(pin, octave, note_t)` — piano note (octave 1..8, note C..B).
  - `playtone(pin, freq, duration)` → `outTone(pin, freq)` — raw Hz.
- **`muteout(pin)` — Arduino-generator workaround.** The generator emits `outTone(pin, 0)` instead of `outMute(pin)`; the firmware `outMute` itself is correct and calls `ledcWrite(channel, 0)` (verified from firmware: actuator.cpp:167). The workaround lives in `robot.js:249` (the `outMute` call is commented out). Audible artefacts from the tone-0 idiom are observable in `tokymole`, `tokybird`, `tokyconnect`, `iot-coffee`, etc.
- **Audio and servo/motor cannot share an OUT pin simultaneously** — they all multiplex through the same `outWrite*` path. In practice many games (tokymole, tokybird, tokyconnect4) drive a NeoPixel **and** play notes on OUT1 (GPIO 23); the strip just flickers briefly during notes — known and accepted (see §14).

## 8. BLE: unified Profile B wire path (gamepad + Web App + AI agent)

The gamepad, the auto-built Web App, and the AI-agent runner all share **one** BLE service/characteristic and **one** firmware code path. Treat the older "BLE Gamepad service vs WebApp bridge" framing as obsolete — they are the same wire. (verified: validated-facts.md §"BLE service / characteristic IDs", §"BLE frames", agent-architecture.md §1–§2.)

### 8.1 Profile B — the current path (used by everything modern)

- **Service `0x00EE`, single characteristic `0xEE01`** (read+write on one handle). (src: `01-editor-bridge/01-ble-slider-fallback.js:5-9`; live `main.js L1567-1631`.)
- Payloads are binary `funcId`-prefixed frames, **not** JSON text.
- The editor tab (`main.js`) owns the BLE connection; webapp and `agent.html` tabs reach it via `BroadcastChannel('tokymaker-webapp')`.

**funcId table (Profile B, characteristic `0xEE01`):**

| funcId | Direction | Payload | Used by | Notes |
|---|---|---|---|---|
| `0x80` | Device → Browser | gamepad button state | Tokymaker gamepad page | (src: validated-facts.md L25; README of validated folder. Not exercised in AI path.) |
| `0x81` | Browser → Device | `[slotId(0..2), value(0..255)]` (2 bytes) | gamepad sliders, `webApp_receive`, AI agent actuator writes | Same firmware path. Constant name `FUNC_CMD_REMOTE_SLIDER`. Firmware reads with `getSlider(0..2)`. (src: `01-editor-bridge/01-ble-slider-fallback.js:14, 34-39`.) |
| `0x83` | Device → Browser | webapp/sensor frames demultiplexed by `demuxWebAppFrames` in `getInfoFromDevice`, republished as `{type:'data', name, value}` on `tokymaker-webapp` | `webApp_send` blocks, agent.html sensor input | (src: `01-editor-bridge/01-ble-slider-fallback.js:7-8`.) |
| `0xF1` | (program upload) | n/a to AI path | flashing pipeline | Listed for completeness — not in the validated-facts BLE snapshot; the AI category never emits this. |

Outbound clamp: `Math.max(0, Math.min(255, Math.round(Number(value)||0)))` (src: `01-editor-bridge/01-ble-slider-fallback.js:34`). Invalid `slotId` (<0 or >2) → `console.warn` and frame dropped (src: ibid `:30-33`).

### 8.2 Profile A — legacy text-JSON bridge (still wired but unused by modern code)

- **Service `0x00FF`, characteristic `0xFF01`** (notify, device→browser) and **`0xFF02`** (write, browser→device). (src: `01-editor-bridge/02-ble-profile-a.js:27-31`; live `main.js L1620-1689`.)
- Payload encoding = **JSON text** `{name, value}` (UTF-8). (src: `02-ble-profile-a.js:38-49, 56-60`.)
- `_setupWebAppBridge` silently no-ops if firmware does not expose `0x00FF`. (src: `02-ble-profile-a.js:65-68`.)
- Retained for older programs that predate the AI category. **Modern `webApp_send` / `webApp_receive` / `aiAgent_design` do NOT use Profile A.** Wave-2 docs that describe the bridge as `0x00FF/0xFF01` are describing this legacy path. (verified: agent-architecture.md §2.4 L147-155.)

### 8.3 What rides on Profile B

- **Tokymaker BLE gamepad** — 6 buttons + 2 sliders, all delivered on Profile B `0xEE01` via funcIds `0x80` (buttons) and `0x81` (sliders).
  - Buttons: `A=0, B=1, UP=2, DOWN=3, LEFT=4, RIGHT=5`. Blocks: `isGamepadButtonClicked`, `isGamepadButtonPressing`.
  - Sliders: `SliderA=0, SliderB=1`. Block: `GamepadSliderInput` → `getSlider(id)`. Wire values are 0..255; `getSlider` returns the raw 0..255.
- **Web App typed bridge** (`webApp_send` / `webApp_receive`) — same Profile B characteristic, same funcIds. `webApp_receive` consumes funcId `0x81` slots 0..2 (firmware-side: `getSlider(0..2)`). `webApp_send` rides funcId `0x83` device→browser. There is no separate "console pipe" — sends go through the same `0xEE01` characteristic. (verified: validated-facts.md §"BLE frames"; agent-architecture.md §1–§2.)
- **AI-agent runner** (`agent.html`) — opens a new tab, joins `BroadcastChannel('tokymaker-webapp')`, and emits `{type:'send', name, value}` messages that the editor tab translates into the same `0x81` slot frames. (src: `03-agent-runner/agent.html:564`; agent-architecture.md §1 path 2.)

### 8.4 Variable→slot mapping (browser-resident; constrains how the MCP must address the board)

There is **no on-device manifest**. The board only ever sees `getSlider(0..2)` reads — it has no notion of variable names. The name→slot mapping is computed in the browser, in the editor tab, every time a `{type:'send', name, value}` arrives on `BroadcastChannel('tokymaker-webapp')`. (verified: validated-facts.md §"Variable-to-slot mapping" L60-67; agent-architecture.md §4.)

Algorithm (src: `01-editor-bridge/01-ble-slider-fallback.js:20-29`):

1. Call `_getBlocksByType('webApp_receive')` on the workspace. This returns blocks in **document order**.
2. For `i = 0; i < blocks.length && i < 3; i++`, compare `workspace.getVariableById(block.getFieldValue('varName')).name` against the incoming `name`. First hit wins → `slotId = i`.
3. If the webapp pre-resolves `slotId` itself (auto-generated webapp's `TokyBridge` does this), it includes `slotId` in the message and the scan is skipped (`slotId < 0` triggers the scan). `agent.html` never includes a slotId, so the AI agent always uses the editor's scan.

**Consequences (these are hardware-shaped constraints even though the mechanism is software):**

- The slot of a variable equals the **document-order position** of its `webApp_receive` block. Reordering blocks reorders slots.
- The Nth `webApp_receive` block (N=1,2,3) writes `getSlider(N-1)` on the device.
- Anything past the 3rd `webApp_receive` block is silently dropped (`console.warn`). (src: `01-ble-slider-fallback.js:23, 30-33`.)
- Match is by **variable model `name`** (via the variable id → name lookup), not by the field's literal text — so two blocks bound to the same variable resolve to the same first-occurrence slot.
- The MCP cannot ask the device "what variables exist?" — it must read the program XML and replicate this algorithm itself.

### 8.5 Value-range layering (the three numbers are NOT contradictions, they're different layers)

| Layer | Range | Source |
|---|---|---|
| **BLE wire** (funcId `0x81` payload byte 1) | **integer 0..255** | clamp in `01-editor-bridge/01-ble-slider-fallback.js:34`; verified: validated-facts.md §"Limits" L33 |
| **Auto-built webapp UI** Number sliders (`_buildHtml`) | **integer 0..100** by default unless an `outRanges` entry overrides it | `02-webapp-ml-engine/02-buildHtml-template.html:115`; validated-facts.md L76 |
| **AI-agent system prompt** outgoing values declared to Gemini | **integer 0..255** ("0 = off, 100 = full on") | `06-system-prompts/01-webapp-generate-prompt.js:25`; validated-facts.md L188 |
| **AI-agent setup popup** per-output min/max | **default 0..100**, user-overrideable | `04-blockly-blocks/03-showAIAgentPopup.js:87, 91`; validated-facts.md L143 |
| **agent.html per-action clamp** | clamped to `outRanges[name].{min,max}` before posting | `03-agent-runner/agent.html:560-563`; validated-facts.md L116 |

These don't disagree. The wire accepts 0..255; the default UI authors with 0..100 to match the firmware-side `getSlider`'s typical pre-AI use as a "percent" knob; the agent prompt advertises the wire's true range so Gemini can use the full resolution. **MCP rule:** if you control the value, use 0..255 to match the wire; if you are reasoning about what the auto-built UI will send, expect 0..100.

## 9. WiFi & MQTT (Adafruit IO)

- `wifi_set(ssid, pass)` → `wifiStart("ssid","pass")` in setup.
- `iotplatform_login(user, key)` injects:
  ```cpp
  mqttSetServer("io.adafruit.com",1883);
  mqttSetUsr("user","key");
  mqttSetTopic("user/f","user/f");
  mqttStart();
  ```
- The broker is **hard-coded** to `io.adafruit.com:1883`. The topic prefix is hard-coded to `<user>/f`. Custom MQTT brokers are not supported by these blocks.
- Operations:
  - `iotplatform_publish(feed, value)` → `mqttPublish("feed", data)`.
  - `iotplatform_getdata(feed)` → `mqttGetData("feed")`, with `mqttAddSubscribe("feed")` injected at setup.
  - `iot_isconnected` → `mqttGetState()` (Boolean).
- **AIO free-tier rate limit.** Adafruit IO throttles each feed at roughly 1 publish/second on the free plan (unverified — TODO confirm exact published value, but every IoT XML pairs publishes with `timer_every` at ≥500 ms). Recommended: gate every `iotplatform_publish` behind a `timer_every` of at least 1 s per feed.
- WiFi/MQTT calls can block; pair the loop with `timer_every` so the rest of the program stays responsive.

## 10. Adafruit feed inventory

Every `iotplatform_publish` / `iotplatform_getdata` feed string observed in the corpus, joined with the family it belongs to. The username prefix comes from the same XML's `iotplatform_login` block — Adafruit IO topics are `<user>/f/<feed>`. Direction is `pub` if `iotplatform_publish` references the feed, `sub` if `iotplatform_getdata` does, `pub+sub` for both.

| Feed (`<user>/f/<feed>`) | Families | Direction | Notes |
|---|---|---|---|
| `<aio_user>/f/x_axes` | iot-catiot | pub | accelerometer X |
| `<aio_user>/f/y_axes` | iot-catiot | pub | accelerometer Y |
| `<aio_user>/f/Domotica` | iot-weather-luz-castelldefels | pub+sub | dashboard light control |
| `<aio_user>/f/ISS` | iot-iss-tracker (via `Tokymaker_ISS_Makezine2`) | sub | ISS position feed |
| `<aio_user>/f/Tim` | iot-tim | pub+sub | Tim toy state |
| `<aio_user>/f/test` | iot-cortana, iot-iss-tracker | pub+sub | generic test feed |
| `<aio_user>/f/test.coffee` | iot-coffee | pub | coffee counter (grouped under `test`) |
| `<aio_user>/f/weather` | iot-weather-luz-castelldefels (`IOT_Toky_weather*`), iot-cortana (`Tokycloud_plus_cortana_V1`) | pub+sub | weather state |
| `<aio_user>/f/umbrella.rain` | iot-umbrella | sub | rain forecast |
| `<aio_user>/f/light` | tokybot-weather-station | pub | luminosity |
| `<aio_user>/f/luz` | tokybot-weather-station | pub | luminosity (es) |
| `<aio_user>/f/temp` | tokybot-weather-station | pub | temperature |
| `<aio_user>/f/led.red` | iot-lamplight | sub | RGB lamp red channel |
| `<aio_user>/f/led.green` | iot-lamplight | sub | RGB lamp green channel |
| `<aio_user>/f/led.blue` | iot-lamplight | sub | RGB lamp blue channel |
| `<aio_user>/f/led.ledon` | iot-lamplight | sub | lamp on/off |
| `<aio_user>/f/sensors.in1..in5` | mini-iot-projects-to-start (sub-project #5; XMLs relocated from `tokyiot-demo`) | pub | analog inputs IN1..IN5 fan-out |
| `<aio_user>/f/sensors.button` | mini-iot-projects-to-start | pub | button state |
| `<aio_user>/f/sensors.light` | mini-iot-projects-to-start (sub-project #1, IN1) | pub | light sensor |
| `<aio_user>/f/sensors.rotation` | mini-iot-projects-to-start (sub-project #1, IN3) | pub | rotation/pot |
| `<aio_user>/f/sensors.slider` | mini-iot-projects-to-start | pub | gamepad slider mirror |
| `<aio_user>/f/sensors.temp` | mini-iot-projects-to-start | pub | temperature |
| `<aio_user>/f/sensors.humidity` | mini-iot-projects-to-start | pub | humidity |
| `<aio_user>/f/sensors.bat` | mini-iot-projects-to-start | pub | battery level |
| `<aio_user>/f/sensors.photocell` | mini-iot-projects-to-start | pub | LDR |
| `<aio_user>/f/actuator.onoff` | mini-iot-projects-to-start | sub | actuator switch |
| `<aio_user>/f/proyecto.x` | ar-experiments (`AR_GEG_conference`) | pub+sub | AR demo |
| `<aio_user>/f/fridge` | iot-fridge (`XCJ_fridge_2`) | pub+sub | fridge door |
| `benjax/f/pomodoro.state` | pomodoro (multiple), ar-experiments (`AR_pomodoro`), ottoky-control-gamepad | pub+sub | pomodoro phase |
| `benjax/f/pomodoro.freeclock` | pomodoro (`pomodoro_javier`, `pomodoro_tokymaker2`), ottoky-control-gamepad | pub+sub | wallclock |
| `benjax/f/pomodoro.freereal` | pomodoro, ottoky-control-gamepad | pub+sub | real-time mirror |
| `Tracy42/f/gaggia.temp` | iot-coffee (`coffee_v9`) | pub | espresso machine temp |
| `Tracy42/f/gaggia.input` | iot-coffee (`coffee_v9`) | pub+sub | input event |
| `Tracy42/f/gaggia.error` | iot-coffee (`coffee_v9`) | pub | fault flag |
| `AES_Jugaarland/f/greenhouse.bulb` | aes-arm (`green house _ iot`, `green_house_iot_AR`) | pub+sub | grow-light |
| `AES_Jugaarland/f/greenhouse.fan` | aes-arm | pub+sub | fan |
| `AES_Jugaarland/f/greenhouse.pump` | aes-arm | pub+sub | water pump |
| `AES_Jugaarland/f/greenhouse.water` | aes-arm | pub | water level |
| `AES_Jugaarland/f/greenhouse.temp` | aes-arm | pub | temperature |
| `AES_Jugaarland/f/greenhouse.light` | aes-arm | pub | LDR |
| `AES_Jugaarland/f/greenhouse.co` | aes-arm | pub | CO sensor |
| `<aio_user>/f/snake.hs` | tokysnake-iot (4 XML variants) | pub+sub | high-score sync |
| `<aio_user>/f/telepresence.up`/`.down`/`.left`/`.right`/`.head` | telepresence-robot | sub | motion commands |
| `<aio_user>/f/time` | tokypong (`pong2.8_4.2`, `pong_20`) | pub+sub | clock sync |
| `<user>/f/money*` | iot-money-cat (`money cat miguel`) | pub | (feed name not extracted — uses variable-driven topic; unverified — TODO confirm) |

Feeds with dotted names (e.g. `led.red`, `greenhouse.bulb`) render on the Adafruit IO dashboard as **grouped** under the prefix before the dot — this is the canonical idiom for organizing related feeds in one device dashboard.

## 11. WiFi & Adafruit credentials present in corpus (audit-only)

Plaintext credentials extracted from XML files. **Flag for scrubbing before any public release.**

**SSIDs seen:** `<REDACTED_SSID>`, `AES-Guest`, `<REDACTED_SSID>`, `<REDACTED_SSID>`, `<REDACTED_SSID>`, `<REDACTED_SSID>`, `TokyLabs` (variants: `tokylabs`), `TracyHome`, `<REDACTED_SSID>`, `bramtor`. Placeholders that do not need scrubbing: `Your home wifi name (no spaces, please)`, `Your wifi name`, `Your_wifi_name`, `WIFINAME`.

**Adafruit IO usernames seen:** `AES_Jugaarland`, `Toky`, `Tracy42`, `benjax`, `bramtor`, `sgabba`. Placeholders: `Your_adafruit_Key_user`, `your adafruit username`, `your user`.

**Adafruit IO keys.** Several XML files contain what appear to be 32-hex-char API keys in the `pass` field of `iotplatform_login` (e.g. one is visible in `IOT coffee` at user `Toky`). **These are not transcribed here.** They are real credentials and must be scrubbed before public release. Recommend a separate pre-publish pass that strips every `<field name="pass">` inside `iotplatform_login` and `wifi_set` blocks.

## 12. Ottoky bipedal kit

- **4 servos** — leftKnee, rightKnee, leftFoot, rightFoot. Trim angles each 70..110°.
- `ottoky_init(lk, rk, lf, rf)` — required before any other ottoky block. The `port` parameter chooses wiring:
  - `port=0` → uses native OUT pins: outAddServo on **GPIO 23, 26, 25, 5** (OUT1..OUT4).
  - `port=1` → uses dotDrv motor shield (`#define OTTOKY_MOTORSHIELD`), servos S1..S4.
- `ottoky_move(action, speed)` → `ottoky_walk(action, speed)`. Actions: 0=fwd, 1=back, 2=turnLeft, 3=turnRight. Speed 1..10.
- `ottoky_keepaction(pose)` → `ottoky_action(pose)`. Poses: 0=standing, 1=happyFeet.
- `ottoky_dance(type, speed)` → `ottoky_patternDance(type, speed)`. Dances: 0=moonwalk.
- **Timer IDs 0 and 1 are reserved for Ottoky.** Firmware reserves them whether or not Ottoky blocks are present in the user program. Any user `timer_every` is allocated starting from ID 2. Programs that hand-roll timer ID 0/1 use will conflict.
- **Empirical observation:** of 20 walker XMLs in `projects/robotics/ottoky-walker/`, only **1** (`ottoky-ben-modified` family file) uses the `ottoky_*` API. The other 19 hand-code gaits with `outservo` + `delayms`. The MCP should treat **direct-servo hand-coded gaits as the dominant idiom** and recommend `ottoky_*` only as an option.

## 13. Global state in generated firmware

- **10 named static arrays**, each 16 elements: `A, B, C, D, E, F, G, X, Y, Z`. Accessed by `static_array_set/get` with name dropdown 0..9 → A..G,X,Y,Z; index 1..16 (1-based at the block layer).
- **1 global 8×8 matrix.** Set per-cell with `matrix_set_one(row, col, data)`, all-at-once with `matrix_set_all` (eight 8-bit row bitmasks), read with `matrix_get`. This is a pure firmware data structure — `screen_draw_matrix8` does **not** render it (see §6).
- **16 timers maximum** (`TIMER_MAX=16`), IDs 0..15. IDs 0 and 1 reserved for Ottoky (see §12) → **14 user slots 2..15** (verified from firmware: gen_device.cpp:343, arduino.js:110). Each `timer_every` block consumes one slot at code-gen time (`timerAtEvery(g_timerId++, period_ms)`).
- `disable_upload` injects `setUploadProtection(true)` in setup. With this enabled, the board refuses OTA reflash unless **Button B is held at power-on**.

## 14. Empirical pin usage by family

Reverse index. Numbers are family counts; lists are the exact `family_id` values from `projects/MANIFEST.json` that drive that pin in at least one XML.

**OUT1 (GPIO 23) — 47 families.** Dominant NeoPixel strip across the games and IoT lineup: tokysnake, tokypong, tokytetris, tokyconnect, tokyhero, tokywars, tokymole, tokybird, tokyukelele, tokyxmas-greeting, tokytar, tokyjukebox, hypercube, led-strip-effects, matrix-led-art, pomodoro, plotter, music-box, morse, heart-beat, song-starwars, sound-frequencies-module, timer-utility, tokyclock, tokyiot-demo, iot-catiot, iot-coffee, iot-cortana, iot-fridge, iot-iss-tracker, iot-lamplight, ottoky-arm, ottoky-walker, aes-arm, chasing-ball, gamepad-ballgame, linefollower, pid-exercise, rover-jiji, self-driving-porche, tokybot-light-follower, tokybot-merchandising, tokybot-weather-station, tokyfarm, tokypixy-tankhunter, tokyroomba, tug-of-war. **Multiplexed with `playnote`** as the audio buzzer in tokymole, tokybird, tokyconnect, iot-coffee (and many more) — accepted footgun: the strip flickers briefly during note playback.

**OUT2 (GPIO 26) — 27 families.** Buzzer / secondary strip / second servo on dotDrv-equipped robots. Families: aes-arm, gamepad-ballgame, iot-catiot, iot-coffee, iot-cortana, iot-fridge, iot-money-cat, iot-umbrella, led-strip-effects, linefollower, matrix-led-art, music-box, ottoky-arm, ottoky-walker, rover-jiji, tokybot-light-follower, tokybot-merchandising, tokybot-weather-station, tokyconnect, tokyfarm, tokymole, tokypixy-tankhunter, tokypong, tokyroomba, tokysnake, tokytar, tokywars.

**OUT3 (GPIO 25) — 20 families.** Often servo or secondary effect. Families: aes-arm, chasing-ball, gamepad-ballgame, iot-coffee, iot-cortana, iot-weather-luz-castelldefels, linefollower, ottoky-walker, pid-exercise, rover-jiji, self-driving-porche, tokybot-merchandising, tokybot-weather-station, tokyconnect, tokyfarm, tokymole, tokypong, tokyroomba, tokysnake, tokytar.

**OUT4 (GPIO 5) — 16 families.** Lightest-loaded native OUT after OUT5. Families: aes-arm, grua, iot-cortana, linefollower, matrix-led-art, metal-body-remote-robot, ottoky-control-gamepad, ottoky-walker, rover-jiji, space-camp-rover, tokybot-merchandising, tokybot-weather-station, tokyconnect, tokyroomba, tokysnake, tokytank.

**OUT5 (GPIO 27) — 9 families direct.** When dotDrv is present, OUT5 is consumed by the shield. The 9 families that drive OUT5 *directly* (no dotDrv): aes-arm, iot-cortana, linefollower, ottoky-walker, tokybird, tokybot-merchandising, tokybot-weather-station, tokyconnect, tokysnake. All other robotic families use OUT5 as the dotDrv carrier.

**IN1 (GPIO 34) — 45 families.** The dominant analog input — used as the primary slider/pot/sensor in nearly every game and IoT project. Used by every game family except those that read only buttons/touch.

**IN2 (GPIO 33) — 22 families.** Secondary analog: aes-arm, etch-a-sketch, gamepad-ballgame, iot-lamplight, led-strip-effects, linefollower, music-box, ottoky-arm, ottoky-eyes, ottoky-walker, tokybot-light-follower, tokyconnect, tokyfarm, tokyiot-demo, tokymole, tokypet, tokypong, tokysnake, tokytar, tokytetris, tokywars, tokyxmas-greeting.

**IN3 (GPIO 32) — 23 families.** Tertiary analog: aes-arm, avoid-the-wall, etch-a-sketch, gamepad-ballgame, iot-coffee, iot-lamplight, led-strip-effects, linefollower, lovemeter, matrix-led-art, music-box, ottoky-eyes, ottoky-walker, tokyfarm, tokyiot-demo, tokymole, tokypet, tokypong, tokysnake, tokytar, tokytetris, tokywars, tug-of-war.

**IN4 (GPIO 39) — 8 families.** Used by aes-arm, linefollower, tokybot-merchandising, tokybot-weather-station, tokyiot-demo, tokymole, tokysnake, tokytetris.

**IN5 (GPIO 35) — 7 families.** Least used: linefollower, tokybot-merchandising, tokybot-weather-station, tokyiot-demo, tokymole, tokytetris, tokywars.

**New hero-family citations (Wave 2B):** the two single-XML sampler families added since Wave 1 also exercise the dominant pins above. They are not double-counted into the family totals — they're samplers, not standalone projects.
- `mini-projects-to-start` (`projects/educational/`) uses: OUT1 (pin 23) for buzzer + 8-LED NeoPixel strip + servo (sub-projects #1, #2, #3, #5); on-head NeoPixel pin 18 (#4, #8, #9); IN1 (pin 34) rotation sensor (#2, #3, #5, #7); TP1/TP2/TP3 (pins 12/14/13) (#8, #9); OLED at I²C 0x3D (#6, #7). (src: `projects/educational/mini-projects-to-start/README.md:11-17`.)
- `mini-iot-projects-to-start` (`projects/iot/`) uses: IN1..IN5 (pins 34/33/32/39/35) fan-out (sub-projects #1, #5); on-head NeoPixel pin 18 as MQTT-connected indicator (all sub-projects); standard servo on OUT1 (sub-project #4). (src: `projects/iot/mini-iot-projects-to-start/README.md:11-14`.) The `<aio_user>/f/sensors.*` feed family in §10 now belongs here.

**Pin-usage gaps and observations:**
- **IN4 (39) and IN5 (35) are sparsely used** — both appear in fewer than 10 families. When the user asks for "a free input pin," IN4 or IN5 is almost certainly safe in any starting program.
- **OUT5 (27) is the most underused native OUT** in non-robotic programs because most robotic programs convert it to a dotDrv carrier. In a no-shield starting program, OUT5 is the safest free OUT.
- **GPIO 5 (OUT4) is the next most-free** after OUT5.
- The "logical pin 0/1" rows in §14's input table include `read_input`/`isbuttonclicked` references to the onboard A/B buttons — those are not really pin numbers, they are button-ID indices, but they share the `pin` XML field with the OUT/IN GPIO encoding.

## 15. Mutex matrix

| Resource | Excludes | Mechanism |
|---|---|---|
| Sonar (`ultrasonic_read`, SONAR slider source) | Pixy2 (`pixy_*`) | `setHeadPort(0)` vs `setHeadPort(1)` — same physical port |
| Pixy2 I2C | Sonar | same |
| Gamepad slider 0..2, `webApp_receive` 0..2, AI-agent slider writes | (each other — they all alias the same 3 storage slots) | **Same firmware function.** All three clients write funcId `0x81 [slotId, value]` on Profile B `0xEE01`; device-side reads use `getSlider(0..2)` and see whichever client last wrote that slot. Max **3** slots total, integer 0..255. (verified: validated-facts.md §"Limits" L32-36; agent-architecture.md §4.3.) |
| Web App (`webApp_send`/`webApp_receive`/`webApp_design`) | Gamepad (`isGamepadButton*`, `GamepadSliderInput`) | **Runtime mutex — stronger than slot aliasing.** Same BLE characteristic `0xEE01` carries both clients' frames. Mixing them in one program causes BLE write collisions and unpredictable behavior even when slot indices don't overlap. The editor pins a permanent comment on every `webApp_design` block: *"Web App and Gamepad cannot be used at the same time. Both share the same BLE channel — using them together will cause conflicts."* Programs combining `webApp_*` and `Gamepad*` blocks must be rejected by the MCP (validator check `webapp_gamepad_runtime_conflict`, error severity — `mcp-tool-spec.md` §4.1). (src: embedded `<comment>` on `webApp_design` block in `projects/iot/llm-agent-rotation-game/xml/rotation-game.xml` L1-4; live: `04-blockly-blocks/02-aiAgent-design-block.js`.) |
| Audio on OUT pin X (`playnote`, `playtone`) | Servo (`outservo`) or DC drive (`output`) on the same OUT pin | shared `outWrite*` path — only one role per tick |
| dotDrv `output(60..63)` (M1..M4) | dotDrv `outservo(60..63)` (S1..S4) | shared logical IDs route to the same physical port |
| `dotdrv_init` on OUT5 | Direct `output`/`outservo`/`playnote` on OUT5 | OUT5 is consumed by the shield |
| `disable_upload` enabled | OTA reflash | hold Button B at power-on to bypass |
| `ottoky_*` blocks | Timer slots 0 and 1 in `timer_every` | reserved by firmware |
| `setserialrgb` auto-flush | After first `updateserialrgb` anywhere in program | `serialRgbSetUpdateMode(0)` is sticky |

## 15.5 Browser-driven live-control contract (webapp / AI-agent)

This subsection captures the contract a Blockly program must satisfy to be **drivable from the browser** (auto-built webapp or `agent.html`). The full architecture lives in `agent-architecture.md`; this is the hardware-facing summary.

**Capacity**
- **3 slots total** (`REMOTE_SLIDER_NUM = 3`), integer payloads **0..255** on the BLE wire. Shared across gamepad sliders, `webApp_receive`, and AI-agent writes (see §15 mutex matrix). (verified: validated-facts.md §"Limits".)

**Blocks**
- `webApp_send <var>` — **device → browser**. Generates a Profile B funcId `0x83` frame that the editor tab demuxes and rebroadcasts as `{type:'data', name, value}` on `BroadcastChannel('tokymaker-webapp')`. Use one block per **observable**.
- `webApp_receive <var>` — **browser → device**. Allocates one of the 3 slot IDs by document order (see §8.4). On the device, read with `getSlider(0|1|2)`. Use one block per **actuator dimension**.
- (src: `04-blockly-blocks/01-webApp-send-receive.js:7-9`; validated-facts.md §"Blockly blocks".)

**Wire path**
- Profile B service `0x00EE`, characteristic `0xEE01`, funcId `0x81` outbound and `0x83` inbound. See §8.

**Name→slot scan**
- Editor scans `_getBlocksByType('webApp_receive')` in document order; index = slotId. First 3 only; later blocks dropped. See §8.4.

**Contract a program must satisfy to be LLM-drivable**
1. **At least one `webApp_receive` block per actuator dimension** the agent should control (max 3). The variable name is the human-readable label Gemini sees in the system prompt and emits in its `actions` JSON.
2. **At least one `webApp_send` block per observable** the agent should see (sensor reading, state value). The name surfaces as a key in the sensor-text bundle every cycle.
3. **A `webApp_design` or `aiAgent_design` block** declaring the folder name (so the editor can serve `config.json` / `env.js`).
4. For AI-agent specifically: the folder must contain a `config.json` (`{inputs, outputs, phoneSensors, phoneOutputs, objective, decisionMs}`) and an `env.js` with `window.AGENT_API_KEY = "..."`. (src: `04-blockly-blocks/03-showAIAgentPopup.js:325-354`; validated-facts.md L147-150.)

**Mutual exclusion with Gamepad.** If a program declares any `webApp_*` blocks (including `webApp_design`), it MUST NOT also use `Gamepad*` blocks (`GamepadSliderInput`, `isGamepadButtonClicked`, `isGamepadButtonPressing`). The editor itself warns about this in the permanent comment pinned to every `webApp_design` block: *"Web App and Gamepad cannot be used at the same time. Both share the same BLE channel — using them together will cause conflicts."* (src: `projects/iot/llm-agent-rotation-game/xml/rotation-game.xml` L1-4.) See the new row in §15 above and validator check `webapp_gamepad_runtime_conflict` in `mcp-tool-spec.md` §4.1.

**Value-range canonical phrasing.** When the MCP communicates about webapp / receive-slider ranges, use exactly these four statements (propagated across `block-dictionary.md`, `patterns.md`, `agent-architecture.md`, and `MCP-OVERVIEW.md` §5 for consistency):
1. Wire-level: strictly **0..255 integer** per slot.
2. Auto-built webapp UI: **0..100** sliders by default; UI scales whatever range the prompt specifies.
3. Browser → device clamp: any browser-side value is **clamped to 0..255 byte** before BLE write.
4. Authoring tip: prompt the LLM with the **wire range**, not the UI range.

(Detail in §8.5 above; verified: validated-facts.md §"BLE frames"; clamp at `01-ble-slider-fallback.js:34`.)

**Cross-reference:** see `agent-architecture.md` for the BroadcastChannel protocol, watchdog/safety semantics, the `_gattBusy` lock, the agent-think server endpoint, and the full Gemini prompt shape. This subsection is intentionally a slim hardware/firmware summary — the brain of the system lives in the browser.

---

## 16. Pixy2 reference

- I2C address: **user-passed** as `0x50 + addrLast` from the `pixy_init` block's `addrLast` dropdown (verified from firmware: robot.js:589). Default `addrLast=4` → 0x54, which every Pixy project in the corpus happens to use — but the 0x54 value is not hardcoded.
- Modes (set at `pixy_init`): **0 = CCC** (color-connected components), **1 = line**. `pixy_changemode` exists in the block dictionary but is **not used** in any XML in the corpus.
- **CCC block attributes** (`pixy_getblockattr(index, attr)`): 0 = signature, 1 = angle, 2 = id, 3 = age, 10 = x, 11 = y, 12 = width, 13 = height. Index is 1-based. Attrs `< 10` are cast to `(I16)`.
- **Line attributes** (`pixy_getlinevectorattr(1, attr)` / similar): 0 = index, 10 = x0, 11 = y0, 12 = x1, 13 = y1.
- **Signatures.** Only **sig-1** is observed in the entire corpus. The `pixy_ishasblockkind` packs 5 octal digits N5..N1 (each 0..7) into one integer; all real uses pass `1` (sig-1 only).
- **Barcodes.** Line mode supports `pixy_getlinebarcode(1)` returning 0..15. Corpus uses literal barcode constants (e.g. `5`, `6`) feeding `pixy_setnextturn(+90/-90)` for intersection routing.
- **Lamp / LED.** `pixy_setlamp(up, low)` and `pixy_setled(r, g, b)` for low-light environments.
- **Required ordering.** `pixy_getblockattr` requires a prior `pixy_updateblocks` in the same loop tick. `pixy_getlinevectorattr` / `getlinebarcode` / `getintersectionline*` require a prior `pixy_updatelinemainfeatures` in the same tick.

## 17. AR runtime

- **Browser-only — not flashed to the board.** Runs inside the Tokymaker web editor's JS target (`generators/javascript/ar.js`).
- Scene graph is keyed by **string handle**: `ar_*_update('NAME', ...)` creates-or-updates the object named `NAME`. Object type is encoded as a one-letter prefix in the emitted handle:
  - Text `T`, Sphere `S`, Box `B`, Cylinder `L`, Cone `K`, Graph `G`, 3D model `D`.
- `ar_showhide`, `ar_showhide_axes` — toggle visibility.
- `ar_text_update`, `ar_sphere_update(rad)`, `ar_box_update(x,y,z)`, `ar_cylinder_update(rad, h)`, `ar_cone_update(bottomR, topR, h)` (UI label says "Cylinder" — known typo in source), `ar_graph_update(feed, title, xLabel, yLabel)`, `ar_model_update(glbFile)`.
- `ar_scale_3` / `ar_rotation_3` / `ar_position_3` — per-axis X/Y/Z.
- `ar_set_color('TYPEID', colour)` and `ar_set_opacity('TYPEID', percent)`.
- `async_loop` is valid here (uses the JS generator's `async function ... setTimeout` pattern).
- **AR-IoT trio:** `ar_iotplatform_login` / `ar_iotplatform_publish` / `ar_iotplatform_getdata` — accept both Number and String payloads (the Arduino versions are number-only). Authenticate once; poll per animation frame.

## 18. Practical block-count limits

- **Largest XML in corpus:** `TokyTetris_v5_Modified_Aug29_4.2` — 3810 blocks. (Source: `projects/MANIFEST.json` block counts.)
- **Other near-limit programs:** `coffee_v9` (2264), `tokyxmasgreeting_2019` (2238), `otto_v2` (1870), `tokypixy-tankhunter` (533 but very deeply nested).
- **Scaling pattern.** Files > ~2000 blocks split into two camps:
  - **Flat** (Snake variants) — long linear chains with little procedural decomposition. Hard to navigate.
  - **Procedure-decomposed** (Tetris, Mole, Tetris-modified, Coffee v9) — heavily factored via `procedures_defnoreturn` / `procedures_defreturn`.
- **Recommended scaling strategy past ~500 blocks: procedural decomposition.** Tetris and Coffee both scale past 2000 blocks while remaining tractable; the flat Snake variants do not.

---

## Verification status

**All GPIO and I2C constants in §1–§7 are verified** against `block-dictionary.md` "Board and Pin Map" (which in turn cites `blockly/blocks/user_public.js`). Pin-usage counts in §14 are verified against the `projects/MANIFEST.json` XML index using direct `<field name="output_number">` / `<field name="pin">` / `<field name="input_number">` extraction.

**Items flagged unverified:**
- Adafruit IO free-tier rate-limit exact value (§9) — `(unverified — TODO confirm)`. The recommendation of ≥1 s/feed is consistent with what corpus programs do but is not extracted from a documented Adafruit spec in this knowledge base.
- iot-money-cat feed name (§10) — its XML uses a variable-driven feed string we could not resolve to a literal `<feed>` field; `(unverified — TODO confirm)`.
- `pixy_changemode` is in the dictionary but unused in any XML — listed as a documented-but-unused block (not unverified, but worth flagging to the MCP as "do not recommend pattern").
