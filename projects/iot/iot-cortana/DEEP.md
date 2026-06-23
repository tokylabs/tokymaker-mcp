# IoT Cortana — Deep Dive

## 1. Overview
A two-file family that explores using Adafruit IO as a command bus for animated NeoPixel matrix art. The 21-block starter `iot_cortana.xml` teaches the minimum — subscribe to one feed, change one matrix face. The 380-block hero `tokycloud_plus_cortana_v1.xml` extends it to a multi-frame mood lamp that subscribes to a weather feed and publishes its current animation index back. This makes the family ideal for teaching MCP how to compose `iotplatform_getdata` with the global 8×8 `matrix_*` blocks and serial-RGB animation.

## 2. Architecture
The connection lifecycle is the standard pattern: `wifi_set` + `iotplatform_login` are hoisted into Arduino `setup()`, while `iotplatform_publish`/`iotplatform_getdata` operate inside `main_repeat`. Data flow in the hero file:

`mqttGetData("weather")` → variable `mood` → `controls_if` chain dispatching to one of ~12 animation routines → each routine is a `controls_repeat_ext` driving `setserialrgb`/`clrserialrgb` per LED (rows × cols indexed by `repeat_counter`) → optional `iotplatform_publish("weather", mood)` to echo state.

Touchpads provide a local override (`istouchclicked`) so a user can force a face without the cloud — important for offline demos.

## 3. Block-by-block walkthrough
- **Setup** (auto): `wifi_set`, `mqttSetServer/mqttSetUsr/mqttSetTopic/mqttStart` from `iotplatform_login`, `addSerialRgb(pin, n)` for the matrix, `addTouchPad(...)`, `startScreen(0x3D)` for OLED.
- **Main loop** opens with `iot_isconnected` gating an OLED "online" indicator, then reads the `weather` feed into `mood`.
- 26 `controls_if` chains dispatch on `mood` (or on touchpad input) to one of the animations.
- Each animation = a `controls_repeat_ext` loop (12 of them) where `repeat_counter` indexes into the matrix; `matrix_set_all` initialises a face bitmap, then `matrix_get(row,col)` is queried as the boolean per-pixel "on" mask while `setserialrgb` / `clrserialrgb` light/clear the corresponding NeoPixel.
- 65 `variables_set` plus 58 `logic_boolean` constants make up the per-frame bitmaps.
- 5 `random` calls add eye-blink jitter.
- After the animation, an `iotplatform_publish` echoes the current mood back to `weather`.
- A handful of `delayms` calls (×5) gate animation frames.

In the starter the same skeleton collapses to: get `test` feed → if = 1, set one matrix face → publish back `1`.

## 4. Hardware wiring
- NeoPixel matrix on an OUTx pin via `addSerialRgb(pin, n)` (`n ≤ 256`). The default `setserialrgb` field uses pin 18 (on-head LED) in the small file; the hero re-keys to a strip pin.
- Touchpads TP1/TP2/TP3 — local override.
- OLED I2C 0x3D — status line.
- The matrix indexing scheme: the firmware exposes one global 8×8 boolean matrix accessed via `matrix_set_all`/`matrix_get`. NeoPixel index = `(row-1)*8 + (col-1)` in the animation code.

## 5. Adafruit IO topology
| Feed | Direction | Datatype | Purpose |
|---|---|---|---|
| `<aio_user>/f/test` (starter) | pub + sub | Number (command id) | round-trip test |
| `<user>/f/weather` (hero) | sub ×3, pub ×1 | Number (mood id) | mood/state command |

Polling cadence is the main-loop tick (≈50 ms via `main_repeat`); within a tick the same feed is read several times — those reads return the cached value.

## 6. Patterns demonstrated
- **Single-feed echo**: publish back what you read — used by both files.
- **Matrix-as-animation-buffer**: `matrix_set_all` to load a face, then iterate with `controls_repeat_ext` + `matrix_get` to drive serial RGB.
- **Cloud-or-touch input fan-in**: an `or` between `istouchclicked` and `iotplatform_getdata` lets either source trigger a face.
- **Connection-gated render**: animations only run when `iot_isconnected` is true.

## 7. Gotchas
- The hero uses `<user>/f/weather` with template placeholders — *not* a real account. Anyone flashing it must edit `wifi_set` and `iotplatform_login`.
- `clrserialrgb` (×17) followed by per-pixel `setserialrgb` keeps the visible LED count exactly equal to the face bitmap — without it stale pixels persist.
- The hero never calls `updateserialrgb`, so the strip stays in auto-flush mode (each `setserialrgb` writes immediately). If MCP-generated code introduces `updateserialrgb`, it must add it after each frame.
- 12 `controls_repeat_ext` plus `delayms` inside the main loop can starve MQTT keepalives — the firmware tolerates it because the loops are short (~50 ms total).

## 8. MCP authoring guidance
- Use this family as the template whenever the user asks for "remote-controlled LED face/grid/mood lamp".
- Keep one feed per *categorical* input (numeric command id) and dispatch with `controls_if`; for *continuous* inputs use the lamp pattern instead.
- The matrix idiom only works for the single global 8×8 matrix — for larger faces drop `matrix_*` and use raw row/col loops directly.
- Pair with a touchpad fallback whenever the program runs in classrooms (Wi-Fi flaky).

## 9. Variants table
| File | Blocks | Role |
|---|---|---|
| `iot_cortana.xml` | 21 | minimal echo demo |
| `tokycloud_plus_cortana_v1.xml` | 380 | mood-lamp with 12 animation routines |

## 10. Representative XML snippet
```xml
<block type="main_repeat">
  <statement name="DO">
    <block type="controls_if">
      <value name="IF0"><block type="iot_isconnected"/></value>
      <statement name="DO0">
        <block type="variables_set">
          <field name="VAR">mood</field>
          <value name="VALUE">
            <block type="iotplatform_getdata"><field name="feed">weather</field></block>
          </value>
          <next><block type="controls_repeat_ext">
            <value name="TIMES"><block type="math_number"><field name="NUM">8</field></block></value>
            <statement name="DO">
              <block type="setserialrgb">
                <field name="pin">23</field>
                <value name="red"><block type="math_number"><field name="NUM">100</field></block></value>
                <value name="green"><block type="math_number"><field name="NUM">0</field></block></value>
                <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
                <value name="ledNum"><block type="repeat_counter"/></value>
              </block>
            </statement>
          </block></next>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
