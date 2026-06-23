# Tokymaker Blockly — Block Dictionary

This is the human-readable reference companion to `blocks.json`. It documents every Tokymaker-custom block (the "Blockly" in this repo is Google Blockly forked to add Tokymaker hardware blocks; standard blocks like math/logic/text/lists/colour/variables/procedures behave per upstream and are listed briefly at the end).

> **Phase 6g — every param in `blocks.json` now carries a `kind`** of either
> `"field"` (a `<field name="..">VALUE</field>` inline literal — typically
> dropdowns and fixed-choice params) or `"value_input"` (a `<value name="..">`
> slot that MUST contain a child `<block>` such as `math_number`, `text`, or
> `variables_get`). Get this wrong and the Arduino C++ generator emits empty
> args (e.g. `serialRgbSet(18,1,,,)`) and the board misbehaves. Always check
> the param's `kind` in `blocks.json` (via `get_block`) before authoring XML.
> Validator checks `param_field_used_as_value`, `param_value_used_as_field`,
> and `value_missing_child_block` (§4 #43–#45) catch the three common
> mistakes. The pinned counts (`corpus_field_count` / `corpus_value_count`
> / `inferred`) record how each kind was derived from the 215-XML
> working-program corpus.

## Board and Pin Map

Source: `blockly/blocks/user_public.js` and `blockly/generators/arduino/robot.js`.

| Group | Symbol → GPIO/value |
|---|---|
| Inputs | IN1=34, IN2=33, IN3=32, IN4=39, IN5=35, SONAR=201 (virtual) |
| Outputs | OUT1=23, OUT2=26, OUT3=25, OUT4=5, OUT5=27 |
| Built-in buttons | A=0, B=1 |
| Touch pads | TP1=12, TP2=14, TP3=13 |
| On-head built-in LEDs | Left=GPIO 4, Right=GPIO 15 (plain GPIO, NOT NeoPixel) |
| On-head NeoPixel | GPIO 18 (single addressable LED, separate from the built-ins) |
| OLED I2C | address 0x3D, 128×64 |
| Pixy2 I2C | user-passed `0x50 + addrLast` (default 0x54), on sonar port |
| Motor Shield motors | M1..M4 (logical 60..63) on OUT5 |
| Motor Shield servos | S1..S8 (logical 60..67) on OUT5 |
| BLE Gamepad buttons | A=0,B=1,UP=2,DOWN=3,LEFT=4,RIGHT=5 |
| BLE Gamepad sliders | 3 slots — slot 0..2 (`REMOTE_SLIDER_NUM = 3`); shared storage with `webApp_receive` and AI-Agent. The editor UI exposes SliderA=0 and SliderB=1 in the dropdown, but the firmware-side function `getSlider(id)` accepts `id` in `0..2` and there are three storage slots, not two. (verified: validated-facts.md §"Limits"; agent-architecture.md §4.3.) |

Outputs with a logical ID `>= 60` are routed through the dotDrv motor shield helpers (`dotMotor*`, `dotServoSet`) by the Arduino generator; IDs `< 60` are routed to native `outWrite`/`outWriteServo`. The `60` is a *dispatch* threshold in `blockly/generators/arduino/robot.js`, not a PWM value threshold — `outWrite` itself maps `0..100` linearly to PWM duty with no deadband or idle band (verified from firmware: gen_device.cpp:399 / robot.js:150). The sonar port is shared between ultrasonic and Pixy2 — `setHeadPort(0)` is used for sonar, `setHeadPort(1)` for Pixy.

## Inferred Hardware Capabilities

- 5 multipurpose analog/digital inputs scaled 0..100
- 5 multipurpose digital/PWM outputs, each also servo- and tone-capable
- 2 onboard buttons + 3 capacitive touchpads
- Up to 4 NeoPixel strips (≤ 256 LEDs each, helper `addSerialRgb(pin, ledNum)`) — plus a single on-head LED on pin 18
- 128×64 OLED with text, primitives, preset faces, and an 8×16 dot-matrix renderer
- Optional dotDrv motor shield on OUT5 → 4 motors + 8 servos, single/2S/3S battery
- Ultrasonic (max 200 cm) or Pixy2 camera on sonar port (mutually exclusive)
- WiFi + MQTT to io.adafruit.com (port 1883), feeds prefixed `<user>/f/<feed>`
- BLE web gamepad (6 buttons, 2 sliders)
- Tokymaker Web App typed bridge over BLE — reuses gamepad slider channels (max 3 receive vars, 0–255 ints only)
- Tone via `outNote` (octave + note) or `outTone` (Hz)
- Ottoky bipedal robot — 4 servos (left/right × knee/foot), trim 70–110°
- AR runtime (browser-side JS generator only; not Arduino) with sphere, box, cylinder, cone, text, graph, 3D model, transforms, color, opacity
- 10 global 16-element arrays (A..G, X, Y, Z) and a global 8×8 matrix accessible from blocks

## Code-generation Boilerplate

Each Arduino generator pushes entries into shared maps that are flushed into the final program:

- `Blockly.Arduino.setups_` — one-shot calls placed near the top of `setup()` (`outAdd`, `outAddServo`, `addButton`, `addTouchPad`, `addSerialRgb`, `wifiStart`, `mqttSetServer`, `mqttSetUsr`, `mqttSetTopic`, etc.)
- `Blockly.Arduino.setups_post_` — calls at the end of `setup()` (`startButton`, `startTouchPad`, `startSerialRgb`, `startScreen(0x3D)`, `mqttStart`, `setHeadPort(0|1)`, `pixyStart`, `dotDrvStart`)
- `Blockly.Arduino.includes_` — `#include` lines (`face.h`, `ottoky.h`)
- `Blockly.Arduino.macros_` — `#define`s (`OTTOKY_MOTORSHIELD`)

The user’s top-level statements are intended to live inside `main_repeat`, which expands to:

```cpp
for (U16 _cnt_=0; ; _cnt_++) {
  // user statements
  delay(50);
}
```

`repeat_counter` evaluates to `_cnt_+1` so it is 1-based.

---

## Category: Input (`blocks/input.js`, hue 50)

Read sensors and built-in buttons. All input value blocks return Numbers scaled 0–100 (analog) or Booleans (button/touch).

### `read_input`
- Name: **Read INx**
- Returns: Number (0–100)
- Param: `input_number` dropdown IN1..IN5
- Generated:
```cpp
inRead(INx)
```
- Example XML:
```xml
<block type="read_input"><field name="input_number">34</field></block>
```

### `math_mapinput`
- Name: **map INx from min to max**
- Returns: Number
- Params: `input_number` (IN1..IN5, SONAR, SliderA, SliderB), `min`, `max`
- Generated (one of):
```cpp
mapFloat(getSlider(pin),0,100.0,min,max)        // slider
mapFloat(inRead(pin),0,100.0,min,max)           // analog input
mapFloat(getHeadDistance(),3.0,200.0,min,max)   // SONAR → also adds setHeadPort(0)
```

### `isbuttonclicked` / `isbuttonpressing`
- Name: **Button X clicked? / pressing?**
- Returns: Boolean
- Param: `pin` ∈ {A=0, B=1, IN1..IN5}
- Generated:
```cpp
isButtonClicked(pin)      // or isButtonPressing
```
- Setup injects `addButton(pin)` + `startButton()`.

### `istouchclicked` / `istouchpressing`
- Returns: Boolean
- Param: `pin` ∈ {TP1=12, TP2=14, TP3=13}
- Generated:
```cpp
isTouchPadClicked(pin)    // or isTouchPadPressing
```
- Setup: `addTouchPad`, `startTouchPad`.

### `ultrasonic_read`
- Name: **read distance (cm)**
- Returns: Number (0..200)
- Generated:
```cpp
getHeadDistance()
```
- Mutex: uses sonar port. Conflicts with any `pixy_*` block (sets `setHeadPort(1)`).

## Category: Gamepad / BLE (`input.js`, hue 40)

### `GamepadSliderInput`
- Returns: Number 0–100 (UI scaling of the underlying 0..255 wire value)
- Param: editor dropdown labels **SliderA=0, SliderB=1**, but the underlying
  firmware has **3 slots (0..2)** (`REMOTE_SLIDER_NUM = 3`) that are shared
  with `webApp_receive` and the AI-Agent. Slot 2 is reachable from
  `webApp_receive` / AI-Agent writes even though the gamepad block UI only
  surfaces 0 and 1. (verified: validated-facts.md §"Limits".)
- Generated: `getSlider(id)`

### `isGamepadButtonClicked` / `isGamepadButtonPressing`
- Returns: Boolean
- Param: A,B,UP,DOWN,LEFT,RIGHT (0..5)
- Generated: `isRemoteBtnClicked(pin)` / `isRemoteBtnPressing(pin)`

## Category: Web App typed bridge (`input.js`, hue 200)

Tokymaker Web App + in-browser AI-Agent over BLE — piggy-backs on the
gamepad slider channels (Profile B, service `0x00EE`, characteristic
`0xEE01`). These are the **only two** user-facing Blockly blocks for the
webapp/agent bridge. Symbols like `webApp_setNotifyHandle`,
`webApp_Notify`, `webApp_onReceive` that appear in firmware sources are
**C functions, not block IDs** — do not emit them in XML.
(verified: validated-facts.md §"Blockly blocks")

### `webApp_design`
- Direction: editor-only, no Arduino code emitted.
- Params:
  - `FOLDER_BTN` (string): agent folder name on disk (e.g. `"NLCMeetup"`).
    Links the program to its `prompt.txt` + `index.html` + ML-model bundle.
  - `PROMPT_BTN` (button): opens the prompt editor that writes `prompt.txt`.
  - `HTML_BTN` (button): triggers `/api/webapp-generate` to produce
    `index.html` from the current prompt + workspace.
  - `OPEN_BTN` (button): opens the generated webapp in a new browser tab
    and starts the `BroadcastChannel('tokymaker-webapp')` ↔ BLE relay.
- Generated: nothing. This is a workspace-anchor block that only carries
  metadata used by the editor to locate the agent folder on disk.
- Block-internal shape: a top-of-program design block with four labelled
  buttons and a permanently-pinned warning comment authored by the editor:
  > ⚠️ Web App and Gamepad cannot be used at the same time. Both share
  > the same BLE channel — using them together will cause conflicts.
- **Required to use the auto-generated webapp / AI-Agent flow.** The
  `FOLDER_BTN` value is the source of truth for which on-disk folder
  hosts the webapp HTML and ML assets.
- Mutex: never combine a program containing `webApp_design` (or any
  `webApp_*` block) with `GamepadSliderInput` / `isGamepadButton*` blocks
  — see `hardware-map.md` §15 and §15.5.
- (src: `04-blockly-blocks/02-aiAgent-design-block.js` (live: `main.js`
  L2921–2999); rotation-game family
  `projects/iot/llm-agent-rotation-game/xml/rotation-game.xml` L1–4.)

### `webApp_send`
- Direction: device → browser. Sends `(name, value)`.
- Param: variable to send.
- Generated: firmware call that frames the value as a funcId `0x83`
  webapp frame on characteristic `0xEE01`; the editor tab's
  `demuxWebAppFrames` decodes and republishes it as
  `{type:'data', name, value}` on `BroadcastChannel('tokymaker-webapp')`.
- Block-internal shape: a labeled value-output block ("Send Variable
  <var> to AI <folder>").
- Range hint (canonical phrasing, see `hardware-map.md` §15.5):
  - **Wire-level:** strictly **0..255 integer** per slot.
  - **Auto-built webapp UI:** **0..100** sliders by default; UI scales whatever range the prompt specifies.
  - **Browser → device clamp:** any browser-side value is clamped to **0..255 byte** before BLE write.
  - **Authoring tip:** prompt the LLM with the wire range, not the UI range.

### `webApp_receive`
- Direction: browser → device. Receives `(name)` and assigns into a variable.
- Param: variable to assign.
- Generated:
```cpp
<varCode> = getSlider(sliderId);
```
- Block-internal shape: a labeled value-input block ("Receive Variable
  <var> from AI <folder>") with a permanent comment about the limits.
- Wire: editor receives `{type:'send', name, value}` on
  `BroadcastChannel('tokymaker-webapp')`, resolves `name` → `slotId`
  (0..2) by scanning `webApp_receive` blocks in **workspace document
  order**, and emits a funcId `0x81` frame `[slotId, value]` on
  `0xEE01` — reuses the gamepad slider firmware path.
- **Max 3 receive variables per program** (`REMOTE_SLIDER_NUM = 3`);
  values are positive integers **0..255**; slots are **shared with the
  BLE gamepad sliders and the in-browser AI-Agent**. Reordering blocks
  reorders slots — there is no on-device manifest.
  (verified: validated-facts.md §"Limits" and §"Variable-to-slot mapping")

## Category: Output (`blocks/output.js`, hue 20)

Drive OUTx pins, the motor shield, NeoPixels, and the sound output.

### `outputState` — digital high/low
- Params: `output_number` (OUT1..OUT5 or M1..M4), `state` Boolean
- Generated:
```cpp
// OUTx (value < 60)
outAdd(pin);            // setup
outState(pin, state);
// Mx (value >= 60)
dotMotorDirection(pin-60, state);
```

### `output` — PWM 0–100 %
- Params: `output_number` (OUT1..OUT5 or M1..M4), `power` (Number, clamped 0..100)
- Generated:
```cpp
outWrite(pin, power);             // OUTx
dotMotorSpeed(pin-60, power);     // Mx
```

### `outservo` — angle 0–180°
- Params: `output_number` (OUT1..OUT5 or S1..S8), `angle` (Number, clamped 0..180)
- Generated:
```cpp
outAddServo(pin);                  // setup (OUTx only)
outWriteServo(pin, angle);         // OUTx
dotServoSet(pin-60, angle);        // Sx
```

### `playnote` — piano note
- Params: `output_number` OUT1..OUT5, `octave` 1..8 (0..7 emitted), `note` C..B
- Generated:
```cpp
outNote(pin, octave, (note_t)note);
```

### `playtone` — Hz
- Generated: `outTone(pin, frequency);`

### `muteout`
- Generated: `outTone(pin, 0);` — Arduino-generator workaround. The firmware `outMute(pin)` itself correctly calls `ledcWrite(channel, 0)` (verified from firmware: actuator.cpp:167); the workaround lives in the generator (`robot.js:249` has the original `outMute` call commented out).

### `dotdrv_init` — Motor Shield attach
- Params: `battery` (1=3.7V, 2=7.4V, 3=12V), `port` (OUT5 only)
- Generated: empty block body; setup gets:
```cpp
dotDrvStart(battery);
```
- Required before any M1..M4 or S1..S8 block.

## Category: NeoPixel / Serial RGB

### `setserialrgb`
- Params: `pin` (onHead=18, OUT1..OUT5), `red`/`green`/`blue` (0..100), `index` (1..256)
- Generated:
```cpp
addSerialRgb(pin, ledNum);                              // setup
startSerialRgb();                                       // setup_post
serialRgbSet(pin, index, red, green, blue);
```
- onHead pin forces ledNum=1, index=1.

### `clrserialrgb`
- Generated: `clrSerialRgb(pin);`

### `updateserialrgb`
- Generated: `serialRgbUpdate(pin);`
- Also sets `serialRgbSetUpdateMode(0)` → disables auto-flush. After this is used, you must explicitly call this block to push pixel changes.

Cross-reference: `setserialrgb` / `clrserialrgb` / `updateserialrgb` all share the same `addSerialRgb` setup call keyed by pin — declaring multiple strips on different pins is fine, but ≤ 4 total physical strips.

## Category: Display / Screen (`blocks/display.js`, hue 300)

OLED 128×64 over I2C at 0x3D. All `screen_*` blocks add `startScreen(0x3D)` in setup_post.

| Block | Generated |
|---|---|
| `print_screen` | `screenPrint(content);` |
| `clear_screen` | `screenClr();` |
| `update_screen` | `screenUpdate();` |
| `screen_setcursor` | `screenSetCursor(x, y);` (x∈1..128, y∈1..64) |
| `screen_settextsize` | `screenSetTextSize(size);` (1,2,3) |
| `screen_println` | `screenEnter();` |
| `screen_drawPixel` | `screenDrawPixel(1);` |
| `screen_drawline` | `screenDrawLineTo(nextX, nextY);` |
| `screen_drawcircle` | `screenDrawCircle(Radius);` |
| `screen_fillcircle` | `screenFillCircle(Radius);` |
| `screen_paint_image` | `face_set(type);` (`#include "face.h"`) |
| `screen_draw_matrix8` | 8× `face_drawMatrixRow(type, size, row, rowBitmask);` |
| `console_print` | `consolePrint(content);` |

`screen_draw_matrix8` is an 8-row × 16-column checkbox grid; each row’s 16 booleans pack into a bitmask.

## Category: IoT (MQTT — `blocks/iot.js`, hue 180)

Hard-wired to `io.adafruit.com:1883`. Feeds are `<user>/f/<feed>`.

### `wifi_set`
- Setup: `wifiStart("ssid","pass");`. Block body emits empty.

### `iotplatform_login`
- Setup adds:
```cpp
mqttSetServer("io.adafruit.com",1883);
mqttSetUsr("user","key");
mqttSetTopic("user/f","user/f");
mqttStart();
```

### `iotplatform_publish`
- Generated: `mqttPublish("feed", data);`

### `iotplatform_getdata`
- Generated value: `mqttGetData("feed")`
- Setup adds `mqttAddSubscribe("feed");`

### `iot_isconnected`
- Generated value: `mqttGetState()` → Boolean

The `ar_iotplatform_*` blocks are the AR-runtime (browser JS) equivalents and accept either Number or String payloads.

## Category: Camera (Pixy2 — `blocks/input.js` camera section)

Pixy2 on sonar port via I2C. `pixy_init` sets `setHeadPort(1)` — mutually exclusive with `ultrasonic_read`.

### Setup / mode

- `pixy_init` (addrLast 0..9, mode line=1 / CCC=0)  → setup_post: `setHeadPort(1); pixyStart(0x50+addrLast, mode);` (default addr 0x54)
- `pixy_changemode` → `pixyStart(g_PixyAddr, mode);`
- `pixy_setcamerabrightness` → `pixySetCameraBrightness(v);` (0–100)
- `pixy_setlamp` → `pixySetLamp(up, low);` (ON/OFF)
- `pixy_setled` → `pixySetLED(r,g,b);` (0–255)

### CCC mode (color-connected components)

- `pixy_updateblocks` — call once per frame before reading blocks → `pixyUpdateBlocks();`
- `pixy_getblocksnum` → `pixyGetBlocksNum()`
- `pixy_getblockattr` → `pixyGetBlockAttr(index, attr)`  (1-based index; attr codes 0=signature, 1=angle, 2=id, 3=age, 10=x, 11=y, 12=width, 13=height; attr < 10 is cast to `(I16)`)
- `pixy_ishasblockkind` → `pixyIsHasBlockKind(packedSig)` — packs 5 octal digits (N5..N1, each 0..7) into one integer signature
- `pixy_isblockalive` → `pixyIsBlockAlive(id)`

### Line mode

- `pixy_updatelinemainfeatures` — refresh before any line query
- `pixy_setdefaultturn(angle°)` / `pixy_setnextturn(angle°)` — 0=straight, 90=left, -90=right
- `pixy_isnolines`, `pixy_islinevector`, `pixy_islineintersection`, `pixy_islinebarcode` → respective `pixyIs*()`
- `pixy_getlinevectorattr` → `pixyGetLineVectorAttr(1, attr)`
- `pixy_getlinebarcode` → `pixyGetLineBarcode(1)` (0..15)
- `pixy_getintersectionlinesnum` → `pixyGetIntersectionLinesNum(1)`
- `pixy_getintersectionlineangle` → `pixyGetIntersectionLineAngle(1, lineIndex)`

## Category: Ottoky (bipedal robot — `blocks/ottoky.js`, hue 340)

Requires `#include "ottoky.h"`. Uses `g_timerId` slots 0 and 1 (so `timer_every` then starts from 2).

### `ottoky_init`
- Params: trim angles `leftKnee`, `rightKnee`, `leftFoot`, `rightFoot` (each 70–110), `port` (OUT1-4=0 / Motor Shield S1-4=1)
- For port=0, generator runs `outAddServo(23/26/25/5)` (OUT1..OUT4 pins).
- For port=1, defines `OTTOKY_MOTORSHIELD` and uses motor shield.
- Generated: `ottoky_init(lk, rk, lf, rf);`

### `ottoky_move`, `ottoky_keepaction`, `ottoky_dance`
- Generated: `ottoky_walk(action, speed);`, `ottoky_action(action);`, `ottoky_patternDance(type, speed);`
- Actions: 0=forward, 1=backward, 2=turnLeft, 3=turnRight. Speed 1–10. Poses: 0=standing, 1=happyFeet. Dances: 0=moonwalk.

Cross-reference: `ottoky_init` must run once before any other ottoky block.

## Category: Control / Loops (`blocks/control.js`, hue 120)

Mostly stock Blockly extended with Tokymaker-friendly variants:

| Block | Generated |
|---|---|
| `delayms` | `delay(ms);` |
| `main_repeat` (forever loop with 50ms tick) | `for(U16 _cnt_=0;;_cnt_++){ ... delay(50); }` |
| `repeat_counter` (the counter inside main_repeat or controls_repeat_ext) | `_cnt_+1` |
| `controls_repeat_ext` | `for (U16 _cnt_=0; _cnt_<TIMES; _cnt_++){ ... }` |
| `repeat_until` | `for(U16 _cnt_=0; !cond; _cnt_++){ ... delay(1); }` |
| `wait_until` | `while (!cond) { delay(1); }` |
| `break` | `break;` |
| `controls_flow_statements` | `break;` or `continue;` |
| `controls_if` / `controls_ifelse` | `if/else if/else` chain |
| `controls_for` | `for (var = from; var<=to; var++) { ... }` |
| `controls_whileUntil` | `while (cond) { ... }` |
| `timer_every` | `timerAtEvery(g_timerId++, period_in_ms)` → Boolean. Max **16** timers per program (`TIMER_MAX=16`); IDs 0,1 reserved for Ottoky → **14 user-allocatable IDs 2..15** (verified from firmware: gen_device.cpp:343, arduino.js:110). Unit options: millis/second/minute. |
| `async_loop` | (JS target only) `async function repeat_N(){ do { ... setTimeout(repeat_N, delay); } while(0); } repeat_N();` |
| `disable_upload` | Setup-only: `setUploadProtection(true);` — requires button B held at power-on to upload new code |

## Category: Math / Data (`blocks/math.js`, hue 230)

Tokymaker additions on top of stock math:

| Block | Generated |
|---|---|
| `random` (low fixed, high variable) | `randomInt(low, high)` |
| `math_map` | `mapFloat(value, f_min, f_max, t_min, t_max)` |
| `static_array_set` | `arraySet(name, (U8)(index-1), data);` (name dropdown 0..9 → A..G,X,Y,Z; index 1..16) |
| `static_array_get` | `arrayGet(name, (U8)(index-1))` |
| `matrix_set_one` | `matrixSet((U8)(row-1),(U8)(col-1), data);` (row,col 1..8) |
| `matrix_set_all` | Eight `matrixSetRowBit(row, rowBitmask);` from an 8×8 checkbox grid |
| `matrix_get` | `matrixGet((U8)(row-1),(U8)(col-1))` |
| `math_change` | `var += delta;` |

10 static arrays of 16 elements + one global 8×8 matrix are pre-allocated by the firmware.

## Category: Text additions

`text_join_str_num` — Tokymaker concat producing an Arduino `String`:

```cpp
String(A) + String(B)
```

Everything else in `blocks/text.js` is stock Blockly.

## Category: AR (`blocks/ar.js`, hue 305)

These run in the **browser JS** target (Three.js-style runtime), not on the Tokymaker board. All IDs become typed prefixes:

| Block type | Prefix |
|---|---|
| Text | `T` |
| Sphere | `S` |
| Box | `B` |
| Cylinder | `L` |
| Cone | `K` |
| Graph | `G` |
| 3D model | `D` |

| Block | Emit (JS) |
|---|---|
| `ar_showhide` | `await arShow('TYPEID');` / `arHide(...)` |
| `ar_showhide_axes` | `await setupAxis('_AXES_'); await arShow('_AXES_')` |
| `ar_text_update` | `await setupText('TID'); await updateText('TID', string);` |
| `ar_sphere_update` | `await updateSphere('SID', radius);` |
| `ar_box_update` | `await updateBox('BID', x, y, z);` |
| `ar_cylinder_update` | `await updateCylinder('LID', radius, height);` |
| `ar_cone_update` | `await updateCone('KID', bottomR, topR, height);` (UI text incorrectly says "Cylinder") |
| `ar_graph_update` | `await updateGraph('GID', feed, title, xLabel, yLabel);` |
| `ar_model_update` | `await updateModel('DID', glbFile);` |
| `ar_scale_3` / `ar_rotation_3` / `ar_position_3` | scale3/rotate3/position3 by type+ID, X/Y/Z |
| `ar_set_color` | `await setColor('TYPEID', color);` (Colour input) |
| `ar_set_opacity` | `await setOpacity('TYPEID', percent);` |
| `ar_iotplatform_*` | AR-runtime MQTT counterparts of the Arduino IOT blocks (accepts strings as well as numbers) |

Browser generator file: `generators/javascript/ar.js`.

## Category: Procedures (stock)

`procedures_defnoreturn`, `procedures_defreturn`, `procedures_callnoreturn`, `procedures_callreturn`, `procedures_ifreturn`, plus the mutator helpers `procedures_mutatorarg`, `procedures_mutatorcontainer`.

## Stock Blockly Categories (briefly)

- **Logic** (`blocks/logic.js`, hue) — `logic_compare`, `logic_operation`, `logic_negate`, `logic_boolean`, `logic_null`, `logic_ternary`. Standard behavior.
- **Math** — standard `math_number`, `math_arithmetic`, `math_single`, `math_trig`, `math_constant`, `math_number_property`, `math_round`, `math_on_list`, `math_modulo`, `math_constrain`, `math_random_int`, `math_random_float`.
- **Text** — standard `text`, `text_join`, `text_append`, `text_length`, `text_isEmpty`, `text_indexOf`, `text_charAt`, `text_getSubstring`, `text_changeCase`, `text_trim`, `text_print`, `text_prompt_ext`.
- **Lists** — standard create/length/indexOf/getIndex/setIndex/getSublist/sort/split/reverse.
- **Colour** — `colour_picker`, `colour_random`, `colour_rgb`, `colour_blend`.
- **Variables** — `variables_get`, `variables_set`.

---

## Mutual exclusions and ordering gotchas

- **Sonar port** is owned by either `ultrasonic_read` (`setHeadPort(0)`) **or** Pixy (`setHeadPort(1)`). Don't use both in the same program.
- **OUT5** is repurposed by `dotdrv_init` (motor shield) and by any direct `output`/`outservo` on OUT5 — pick one.
- **Mx / Sx** blocks require `dotdrv_init` somewhere in the program.
- **NeoPixel `updateserialrgb`** switches the strip into non-instant mode permanently — once added, every `setserialrgb` requires a matching `updateserialrgb`.
- **`timer_every` IDs**: 0 and 1 are reserved for Ottoky; firmware cap is `TIMER_MAX=16` → 14 user IDs (2..15).
- **`webApp_receive`** shares slider channels with the gamepad and is limited to 3 vars / positive ints 0–255.
- **`pixy_getblockattr`** requires a prior `pixy_updateblocks` in the same loop tick.
- **`pixy_getlinevectorattr` / `getlinebarcode` / `getintersectionline*`** require a prior `pixy_updatelinemainfeatures` in the same tick.
- **`ottoky_*`** blocks require `ottoky_init` first.
- **`iotplatform_*`** require `wifi_set` and `iotplatform_login` in setup ordering (both run from setup helpers regardless of placement, but program will fail if `wifi_set` is missing).
- **Screen blocks** all share one `startScreen(0x3D)` setup call — no init block is needed.

## Category: Browser-defined / editor-only blocks (NOT in `blockly/` fork)

The blocks below are defined directly in
`tokymaker-editor-source/public/static/js/main.js` (and one in
`toky-micropython.js`), **not** in the standalone `blockly/` fork. They hook
into browser-only APIs (File System Access, `webAppEngine`, lazy-loaded ML
libraries) so they cannot live in a headless Blockly bundle. Anyone trying
to reproduce the Tokymaker editor outside the website MUST also load these
sources, or the toolbox entries `aiModel_design`, `aiAgent_design`,
`toky_micropython` will be undefined.

### `aiModel_design`
- Label: `Train AI model  [📁 OPEN FOLDER]  [▶ Train]`. Colour 270.
- Direction: editor-only, no Arduino code emitted (`main.js:3411,3414`).
- Params:
  - `FOLDER_BTN` (string): pick the on-disk folder for the trained model.
    Clicking invokes `window.showDirectoryPicker({mode:'readwrite'})`
    (`main.js:2701`), then registers the resulting
    `FileSystemDirectoryHandle` into `webAppEngine.getFolderMap()[name]`
    AND caches it on the block at `block._aiDirHandle` (`main.js:2702-2708`).
  - `TRAIN_BTN` (button): re-requests `readwrite` permission, then calls
    `openAITrainerPopup(folder, dirHandle)` (`main.js:2737-2745`).
- Lazy load (one-shot): `tfjs@4.22.0` + `@teachablemachine/image@0.8.5`
  from `cdn.jsdelivr.net`, then `static/js/ai.js?v=16`
  (`main.js:2842-2882`). Stored under `window._aiLibsLoaded` flag.
- Disk artifacts under the folder (written by `aiTrainer`): conventionally
  `model.json`, `metadata.json`, `weights.bin` (Teachable-Machine bundle).
  *(Exact filenames live in `ai.js`, not enumerated here.)*
- Block-delete hook clears `_aiPopups[folderName]` so closing/re-adding
  the block recycles the popup state (`main.js:2884-2900`).
- (src: `main.js` L2690-2754, generators L3409-3415.)

### `aiAgent_design`
- Label: `Design AI-Agent  [OPEN FOLDER]  [⚙ Setup]  [▶ Open Agent]`.
  Colour 270.
- Direction: editor-only, no Arduino code emitted (`main.js:3419,3422`).
- Params:
  - `FOLDER_BTN` (string): `window.showDirectoryPicker({mode:'readwrite'})`
    (`main.js:2932`). Handle registered in `webAppEngine.getFolderMap()`
    and on `block._aiDirHandle` (`main.js:2935-2939`).
  - `PROMPT_BTN` (button, `⚙ Setup`): calls
    `window.showAIAgentPopup(folder, dirHandle)` — the popup writes
    `config.json` (JSON, indent 2) and `env.js`
    (`window.AGENT_API_KEY = "..."`) into the folder (see
    `agent-architecture.md` §7.3). (`main.js:2964-2968`)
  - `OPEN_BTN` (button, `▶ Open Agent`):
    `window.open('static/agent.html?folder=' + encodeURIComponent(folder), '_blank')`
    (`main.js:2988`).
- In-memory state cache: `window._aiAgentState[folderName]`, cleared on
  block delete (`main.js:2902-2915`).
- Relationship to `webApp_design`: both anchor a folder picked through the
  File System Access API. `aiAgent_design` adds the agent runner
  (`static/agent.html`) on top of the same `webAppEngine`-managed folder
  shape — an agent IS a webapp with an LLM controller.
- (src: `main.js` L2919-2997, generators L3417-3423.)

### `toky_micropython`
- Label: `MicroPython` + variable side-input slots + a code text field +
  outputs statement slot. Colour 160.
- **Misnomer.** This block does **not** switch to a MicroPython target,
  and the Tokymaker firmware does **not** bundle a MicroPython
  interpreter. It is NOT a `compile_xml` `target` switch — the v1
  `compile_xml` enum accepts only `"arduino"`, and this block is a
  Python-syntax C++ injection inside that single target (per
  mcp-tool-spec-v2 §17 #4). The block accepts Python-syntax source in
  its `CODE` field, then transpiles it to C++ at generation time via the
  hand-written `pyToC` function
  (`toky-micropython.js:622-705`). The resulting C++ is embedded into
  the normal Arduino patch and travels the same
  `Blockly.Arduino.workspaceToCode → /sendCode → patch.bin → BLE`
  pipeline as every other block.
- Params:
  - `HW_n` (value inputs, side, auto-growing): accepts
    `read_input`, `isbuttonclicked`/`pressing`, `istouchclicked`/`pressing`,
    `ultrasonic_read`, `isGamepadButtonClicked`/`Pressing`,
    `GamepadSliderInput`, `variables_get`. Each connection exposes a
    named identifier (e.g. `in_1`, `btn_A`, `slider_A`) usable in `CODE`.
    (`toky-micropython.js:42-321, 402-436`)
  - `CODE` (multiline text, custom field): the Python-syntax body.
  - `OUTPUTS` (statement slot): chain of `output`, `outputState`,
    `playtone`, `playnote`, `muteout`, `outservo`, `clear_screen`,
    `update_screen`, `print_screen`, `screen_setcursor`, `screen_println`,
    `screen_settextsize`, `screen_drawPixel`, `screen_drawline`,
    `screen_drawcircle`, `screen_fillcircle`, `screen_paint_image`,
    `console_print`, `variables_set`.
- Transpile surface (`pyToC`): `def f(...):` → `void f(...) {…}`,
  `if/elif/else:`, `while:`, `for var in range(...)`, first-set assignment
  → `float var = …;`, repeated-set → plain assignment, `#` comments →
  `//`. **Not supported:** classes, list/dict comprehensions, decorators,
  f-strings, multi-line strings, exceptions, generators. Pin-port lookup
  tables at `toky-micropython.js:26-32`.
- Parallel `Blockly.arduinoJS` generator (`pyToJS`, L776-836) emits JS for
  the right-hand preview pane.
- (src: `toky-micropython.js` L358-471 (block), L911-973 (generators);
  loaded by `index.html:25`.)

## Files

- Block definitions: `blockly/blocks/*.js`
- Arduino C++ generators: `blockly/generators/arduino/*.js`
- ArduinoJS (runtime-emitted JS for firmware): `blockly/generators/arduinoJS/*.js`
- Browser JS generator (AR + simulation): `blockly/generators/javascript/*.js`
- Shared dropdown/pin constants: `blockly/blocks/user_public.js` (`UsrPub`)

<!-- BEGIN: param-kind-appendix (auto-generated by scripts/regen_param_kind_appendix.py) -->

## Appendix — Param `kind` reference (Phase 6g)

Auto-generated from `blocks.json`. For each Tokymaker block, lists every declared param with its `kind` (`field` or `value_input`) and the underlying data type. Inferred entries (param never appeared in the 215-XML working corpus) are marked `*` and should be treated as best-effort.

| block_id | param | kind | type | source |
|---|---|---|---|---|
| `read_input` | `input_number` | `field` | dropdown | corpus (384x field) |
| `math_mapinput` | `input_number` | `field` | dropdown | corpus (95x field) |
| `math_mapinput` | `min` | `field` | number | corpus (95x field) |
| `math_mapinput` | `max` | `field` | number | corpus (95x field) |
| `isbuttonclicked` | `pin` | `field` | dropdown | corpus (25x field) |
| `isbuttonpressing` | `pin` | `field` | dropdown | corpus (6x field) |
| `istouchclicked` | `pin` | `field` | dropdown | corpus (150x field) |
| `istouchpressing` | `pin` | `field` | dropdown | corpus (27x field) |
| `GamepadSliderInput` | `input_number` | `field` | dropdown | corpus (33x field) |
| `isGamepadButtonClicked` | `pin` | `field` | dropdown | corpus (37x field) |
| `isGamepadButtonPressing` | `pin` | `field` | dropdown | corpus (71x field) |
| `outputState` | `output_number` | `field` | dropdown | corpus (123x field) |
| `outputState` | `state` | `value_input` | Boolean | corpus (123x value) |
| `output` | `output_number` | `field` | dropdown | corpus (139x field) |
| `output` | `power` | `value_input` | Number | corpus (139x value) |
| `outservo` | `output_number` | `field` | dropdown | corpus (596x field) |
| `outservo` | `angle` | `value_input` | Number | corpus (596x value) |
| `playnote` | `output_number` | `field` | dropdown | corpus (89x field) |
| `playnote` | `octave` | `field` | dropdown | corpus (89x field) |
| `playnote` | `note` | `field` | dropdown | corpus (89x field) |
| `playtone` | `output_number` | `field` | dropdown | corpus (30x field) |
| `playtone` | `Frequency` | `value_input` | Number | corpus (30x value) |
| `muteout` | `pin` | `field` | dropdown | corpus (38x field) |
| `setserialrgb` | `pin` | `field` | dropdown | corpus (1273x field) |
| `setserialrgb` | `red` | `value_input` | Number | corpus (1273x value) |
| `setserialrgb` | `green` | `value_input` | Number | corpus (1273x value) |
| `setserialrgb` | `blue` | `value_input` | Number | corpus (1273x value) |
| `setserialrgb` | `index` | `value_input` | Number | corpus (1273x value) |
| `clrserialrgb` | `pin` | `field` | dropdown | corpus (191x field) |
| `updateserialrgb` | `pin` | `field` | dropdown | corpus (10x field) |
| `dotdrv_init` | `battery` | `field` | dropdown | corpus (41x field) |
| `dotdrv_init` | `port` | `field` | dropdown | corpus (41x field) |
| `console_print` | `content` | `value_input` | String | corpus (2397x value) |
| `print_screen` | `content` | `value_input` | String | corpus (907x value) |
| `screen_setcursor` | `x` | `value_input` | Number | corpus (962x value) |
| `screen_setcursor` | `y` | `value_input` | Number | corpus (962x value) |
| `screen_settextsize` | `size` | `field` | dropdown | corpus (523x field) |
| `screen_drawline` | `nextX` | `value_input` | Number | corpus (287x value) |
| `screen_drawline` | `nextY` | `value_input` | Number | corpus (287x value) |
| `screen_drawcircle` | `Radius` | `value_input` | Number | corpus (180x value) |
| `screen_fillcircle` | `Radius` | `value_input` | Number | corpus (117x value) |
| `screen_paint_image` | `type` | `field` | dropdown | corpus (5x field) |
| `screen_draw_matrix8` | `type` | `field` | dropdown | corpus (13x field) |
| `screen_draw_matrix8` | `size` | `field` | Number | corpus (13x field) |
| `screen_draw_matrix8` | `D{row}{col}` | `value_input` | Boolean | inferred* |
| `wifi_set` | `ssid` | `field` | String | corpus (30x field) |
| `wifi_set` | `pass` | `field` | String | corpus (30x field) |
| `iotplatform_login` | `user` | `field` | String | corpus (30x field) |
| `iotplatform_login` | `pass` | `field` | String | corpus (30x field) |
| `iotplatform_publish` | `data` | `value_input` | Number | corpus (65x value) |
| `iotplatform_publish` | `feed` | `field` | String | corpus (65x field) |
| `iotplatform_getdata` | `feed` | `field` | String | corpus (49x field) |
| `webApp_design` | `FOLDER_BTN` | `field` | string | corpus (1x field) |
| `webApp_design` | `PROMPT_BTN` | `field` | button | corpus (1x field) |
| `webApp_design` | `HTML_BTN` | `field` | button | corpus (1x field) |
| `webApp_design` | `OPEN_BTN` | `field` | button | corpus (1x field) |
| `webApp_send` | `varName` | `field` | variable | corpus (1x field) |
| `webApp_receive` | `varName` | `field` | variable | corpus (1x field) |
| `aiModel_design` | `FOLDER_BTN` | `value_input` | string | inferred* |
| `aiModel_design` | `TRAIN_BTN` | `field` | button | inferred* |
| `aiAgent_design` | `FOLDER_BTN` | `value_input` | string | inferred* |
| `aiAgent_design` | `PROMPT_BTN` | `field` | button | inferred* |
| `aiAgent_design` | `OPEN_BTN` | `field` | button | inferred* |
| `toky_micropython` | `HW_n` | `value_input` | value_input | inferred* |
| `toky_micropython` | `CODE` | `value_input` | multiline_text | inferred* |
| `toky_micropython` | `OUTPUTS` | `value_input` | statement_input | inferred* |
| `pixy_init` | `addrLast` | `field` | Number | corpus (18x field) |
| `pixy_init` | `mode` | `field` | dropdown | corpus (18x field) |
| `pixy_changemode` | `mode` | `field` | dropdown | inferred* |
| `pixy_getblockattr` | `index` | `value_input` | Number | corpus (40x value) |
| `pixy_getblockattr` | `attr` | `field` | dropdown | corpus (40x field) |
| `pixy_ishasblockkind` | `N1..N5` | `value_input` | Number | inferred* |
| `pixy_isblockalive` | `id` | `value_input` | Number | inferred* |
| `pixy_setcamerabrightness` | `brightness` | `value_input` | Number | corpus (27x value) |
| `pixy_setlamp` | `upState` | `field` | dropdown | corpus (32x field) |
| `pixy_setlamp` | `lowState` | `field` | dropdown | corpus (32x field) |
| `pixy_setled` | `red` | `value_input` | Number | corpus (23x value) |
| `pixy_setled` | `green` | `value_input` | Number | corpus (23x value) |
| `pixy_setled` | `blue` | `value_input` | Number | corpus (23x value) |
| `pixy_setdefaultturn` | `angle` | `field` | Number | corpus (5x field) |
| `pixy_setnextturn` | `angle` | `field` | Number | corpus (8x field) |
| `pixy_getlinevectorattr` | `attr` | `field` | dropdown | corpus (29x field) |
| `pixy_getintersectionlineangle` | `lineIndex` | `value_input` | Number | inferred* |
| `ottoky_init` | `leftKnee` | `field` | Number | corpus (1x field) |
| `ottoky_init` | `rightKnee` | `field` | Number | corpus (1x field) |
| `ottoky_init` | `leftFoot` | `field` | Number | corpus (1x field) |
| `ottoky_init` | `rightFoot` | `field` | Number | corpus (1x field) |
| `ottoky_init` | `port` | `field` | dropdown | corpus (1x field) |
| `ottoky_move` | `action` | `field` | dropdown | corpus (10x field) |
| `ottoky_move` | `speed` | `value_input` | Number | corpus (10x value) |
| `ottoky_keepaction` | `action` | `field` | dropdown | inferred* |
| `ottoky_dance` | `type` | `field` | dropdown | inferred* |
| `ottoky_dance` | `speed` | `value_input` | Number | inferred* |
| `async_loop` | `delay` | `value_input` | Number | corpus (6x value) |
| `async_loop` | `code` | `value_input` | statement | inferred* |
| `main_repeat` | `repeat_code` | `value_input` | statement | inferred* |
| `repeat_until` | `condition` | `value_input` | Boolean | corpus (83x value) |
| `repeat_until` | `branch` | `value_input` | statement | inferred* |
| `wait_until` | `condition` | `value_input` | Boolean | corpus (5x value) |
| `delayms` | `delay_time` | `value_input` | Number | corpus (287x value) |
| `timer_every` | `period` | `field` | Number | corpus (108x field) |
| `timer_every` | `unit` | `field` | dropdown | corpus (108x field) |
| `controls_flow_statements` | `FLOW` | `field` | dropdown | inferred* |
| `controls_repeat_ext` | `TIMES` | `value_input` | Number | corpus (675x value) |
| `controls_repeat_ext` | `DO` | `value_input` | statement | inferred* |
| `random` | `low` | `field` | Number | corpus (283x field) |
| `random` | `high` | `value_input` | Number | corpus (283x value) |
| `math_map` | `value` | `value_input` | Number | corpus (337x value) |
| `math_map` | `f_min` | `field` | Number | corpus (337x field) |
| `math_map` | `f_max` | `field` | Number | corpus (337x field) |
| `math_map` | `t_min` | `field` | Number | corpus (337x field) |
| `math_map` | `t_max` | `field` | Number | corpus (337x field) |
| `static_array_set` | `name` | `field` | dropdown | corpus (2355x field) |
| `static_array_set` | `index` | `value_input` | Number | corpus (2355x value) |
| `static_array_set` | `data` | `value_input` | Number|Boolean | corpus (2355x value) |
| `static_array_get` | `name` | `field` | dropdown | corpus (1413x field) |
| `static_array_get` | `index` | `value_input` | Number | corpus (1413x value) |
| `matrix_set_one` | `row` | `value_input` | Number | corpus (143x value) |
| `matrix_set_one` | `col` | `value_input` | Number | corpus (143x value) |
| `matrix_set_one` | `data` | `value_input` | Number|Boolean | corpus (143x value) |
| `matrix_set_all` | `D{row}{col}` | `value_input` | Boolean | inferred* |
| `matrix_get` | `row` | `value_input` | Number | corpus (195x value) |
| `matrix_get` | `col` | `value_input` | Number | corpus (195x value) |
| `ar_showhide` | `action` | `field` | dropdown | corpus (1x field) |
| `ar_showhide` | `type` | `field` | dropdown | corpus (1x field) |
| `ar_showhide` | `ID` | `value_input` | Number|String | corpus (1x value) |
| `ar_showhide_axes` | `action` | `field` | dropdown | corpus (2x field) |
| `ar_text_update` | `ID` | `value_input` | Number|String | corpus (13x value) |
| `ar_text_update` | `STRING` | `value_input` | String | corpus (13x value) |
| `ar_sphere_update` | `ID` | `value_input` | Number|String | corpus (1x value) |
| `ar_sphere_update` | `radius` | `value_input` | Number | corpus (1x value) |
| `ar_box_update` | `ID` | `value_input` | Number|String | corpus (2x value) |
| `ar_box_update` | `x` | `value_input` | Number | corpus (2x value) |
| `ar_box_update` | `y` | `value_input` | Number | corpus (2x value) |
| `ar_box_update` | `z` | `value_input` | Number | corpus (2x value) |
| `ar_cylinder_update` | `ID` | `value_input` | Number|String | inferred* |
| `ar_cylinder_update` | `radius` | `value_input` | Number | inferred* |
| `ar_cylinder_update` | `height` | `value_input` | Number | inferred* |
| `ar_cone_update` | `ID` | `value_input` | Number|String | inferred* |
| `ar_cone_update` | `b_radius` | `value_input` | Number | inferred* |
| `ar_cone_update` | `t_radius` | `value_input` | Number | inferred* |
| `ar_cone_update` | `height` | `value_input` | Number | inferred* |
| `ar_graph_update` | `ID` | `value_input` | Number|String | corpus (4x value) |
| `ar_graph_update` | `FEED` | `field` | String | corpus (4x field) |
| `ar_graph_update` | `TITLE` | `field` | String | corpus (4x field) |
| `ar_graph_update` | `XLABLE` | `field` | String | corpus (4x field) |
| `ar_graph_update` | `YLABLE` | `field` | String | corpus (4x field) |
| `ar_model_update` | `ID` | `value_input` | Number|String | corpus (5x value) |
| `ar_model_update` | `objFile` | `field` | file .glb | corpus (1x field) |
| `ar_scale_3` | `type` | `field` | dropdown | corpus (8x field) |
| `ar_scale_3` | `ID` | `value_input` | Number|String | corpus (8x value) |
| `ar_scale_3` | `xSize/ySize/zSize` | `value_input` | Number | inferred* |
| `ar_rotation_3` | `type` | `field` | dropdown | corpus (6x field) |
| `ar_rotation_3` | `ID` | `value_input` | Number|String | corpus (6x value) |
| `ar_rotation_3` | `x/y/z` | `value_input` | Number | inferred* |
| `ar_position_3` | `type` | `field` | dropdown | corpus (10x field) |
| `ar_position_3` | `ID` | `value_input` | Number|String | corpus (10x value) |
| `ar_position_3` | `x/y/z` | `value_input` | Number | inferred* |
| `ar_set_color` | `type` | `field` | dropdown | corpus (7x field) |
| `ar_set_color` | `ID` | `value_input` | Number|String | corpus (7x value) |
| `ar_set_color` | `color` | `value_input` | Colour | corpus (7x value) |
| `ar_set_opacity` | `type` | `field` | dropdown | inferred* |
| `ar_set_opacity` | `ID` | `value_input` | Number|String | inferred* |
| `ar_set_opacity` | `opacity` | `value_input` | Number | inferred* |
| `ar_iotplatform_login` | `user` | `field` | String | corpus (3x field) |
| `ar_iotplatform_login` | `pass` | `field` | String | corpus (3x field) |
| `ar_iotplatform_publish` | `data` | `value_input` | Number|String | inferred* |
| `ar_iotplatform_publish` | `feed` | `value_input` | String | inferred* |
| `ar_iotplatform_getdata` | `feed` | `field` | String | corpus (11x field) |

<!-- END: param-kind-appendix -->
