# aes-arm — Deep Dive

## 1. Overview
`aes-arm` is not one project — it is ten classroom projects all authored by "AES arm" that share the same 5-DOF arm chassis but use it as a stand-in for whatever the lesson called for that week. Treat each file as its own sub-project. This DEEP doc covers them individually because they share little in common beyond authorship.

## 2. Mechanical & electrical model
The base hardware (used by `arm-ball-automatic-robot`, `positions`, `calibration`, `surgeon-bot`) is a 5-servo direct-drive arm:

| Joint | Pin | Logical | Range (typical) |
|---|---|---|---|
| Base rotation | OUT1 | 23 | 0..180° |
| Shoulder | OUT2 | 26 | 0..180° |
| Elbow | OUT3 | 25 | 0..180° |
| Wrist | OUT4 | 5 | 0..180° |
| Gripper | OUT5 | 27 | 70..100° (narrow open/close) |

Pots: IN1=34 (base), IN2=33 (shoulder), IN3=32 (elbow), IN4=39 (gripper or wrist). All read as 0..100 and `math_mapinput` converts to degrees.

`green-house-_-iot.xml` is a different rig entirely — it uses dotDrv (`dotdrv_init`) with motor-shield S-pins for a roof vent servo, a soil-pump motor, and external NeoPixels, plus WiFi/MQTT for Adafruit IO. `green_house_iot_ar.xml` is its AR companion that renders the live feed in 3D in the browser.

`ottoky-namaste-door.xml` is a 3-servo door rig (OUT1+OUT2+OUT4) with ultrasonic gating; `door-lights.xml` is just a NeoPixel+LDR night light. `camera-cap-sorting-yellow.xml` and `aes-camera-sorting.xml` use a single servo (OUT1) as a sorting flap, driven by Pixy2 color detection.

## 3. Architecture
There is no single architecture across the family. Each file uses one of:
- **Live teleop** (`surgeon-bot`, `calibration`): `main_repeat` { read pots → map → outservo each joint }.
- **Position recorder/replayer** (`positions`, partially `arm-ball-automatic-robot`): button-gated capture into per-joint variables (or static arrays), then playback procedure.
- **Sensor-event super-loop** (`ottoky-namaste-door`, `door-lights`, sorting variants): `main_repeat` { if (sensor condition) → action }.
- **IoT publish-on-timer** (`green-house-_-iot`): `wifi_set` + `iotplatform_login` setup; `timer_every` gates `iotplatform_publish` of soil/temp readings while a parallel branch drives a servo vent and NeoPixels.
- **AR async render loop** (`green_house_iot_ar`): `async_loop` reading `ar_iotplatform_login` feeds and updating box/cylinder/graph objects.

## 4. Per-file walkthrough (each file is its own project)

### 4.1 `surgeon-bot.xml` (27 blocks)
Pure 4-servo teleop. `disable_upload` at top (classroom lock). `main_repeat` writes four `outservo(OUTx, math_map(read_input(INy), 0, 100, 0, 180))` lines, then the gripper on OUT5 mapped 70..100. The simplest possible 4-DOF teleop in the corpus.

### 4.2 `calibration.xml` (55 blocks)
Teleop plus an OLED HUD: each joint's current angle is `text_join_str_num`ed into a `print_screen` line, plus `console_print` to the Web App. Used to dial in trim offsets before recording positions. Touchpad TP1/TP2 cycle through joints; TP3 prints the current pose to console.

### 4.3 `positions.xml` (91 blocks)
Teach-and-replay. Four pots set the four joints live; **button A clicked** saves the current pose (variables `pos_X_jY`) and increments an index; **button B pressed** plays the saved poses back. Pose storage is via individual variables, not `static_array_set` — a noticeable difference from `arccos.xml` in `ottoky-arm`. `procedures_defnoreturn` per playback action.

### 4.4 `arm-ball-automatic-robot.xml` (183 blocks)
Autonomous pick-and-place. Setup includes `disable_upload`. The loop is a state machine of `repeat_until` blocks driven by touchpad and button states:
- "go to home" (wait until touch) → drive each servo to a fixed angle.
- "approach ball" → ramp through intermediate angles.
- "close gripper" → set OUT5 to closed value with `delayms`.
- "lift / rotate / drop" → another sequence of `outservo` + `delayms`.
- OLED narrates each step via `print_screen`.

### 4.5 `camera-cap-sorting-yellow.xml` (88 blocks)
Pixy2-based sorter for yellow bottle caps.
- `pixy_init(addrLast=4, mode=CCC)`, `pixy_setlamp(1, 0)`, `pixy_setcamerabrightness(50)`.
- `main_repeat`: `pixy_updateblocks` then `pixy_ishasblockkind(<packed yellow sig>)`. If yellow detected → drive flap servo on **OUT1=23** to "yellow chute" angle and light NeoPixel yellow via `setserialrgb`; else → "reject chute" angle and red NeoPixel.
- `delayms` to let the cap fall before resetting.

### 4.6 `aes-camera-sorting.xml` (77 blocks)
Multi-color variant of 4.5. Same scaffolding but multiple `pixy_ishasblockkind` branches for different signature packings, each with its own servo angle and NeoPixel color. `disable_upload` on top.

### 4.7 `ottoky-namaste-door.xml` (97 blocks)
A greeting door using ultrasonic proximity.
- Servos on **OUT1=23**, **OUT2=26**, **OUT4=5** (door hinges + namaste-hand).
- `ultrasonic_read` per tick: if distance < threshold → `controls_repeat_ext` plays the "namaste" hand sweep + opens door; `playtone`/`muteout` chime; matrix face shows a smile via `screen_draw_matrix8`.
- `timer_every` auto-closes after N seconds.
- `disable_upload` for classroom lock.

### 4.8 `green-house-_-iot.xml` (178 blocks)
Full IoT greenhouse.
- `wifi_set("ssid","pass")`, `iotplatform_login` (Adafruit IO).
- Soil moisture on IN1=34, temperature on IN3=32, light on IN2=33, etc.
- `timer_every` publishes readings via `iotplatform_publish("soil", value)` etc., gated on `iot_isconnected`.
- Roof vent servo on **OUT2=26**; pump on dotDrv **M1=60**; NeoPixels on **OUT3 (S2=62)** for mood.
- Local OLED HUD prints all sensor values.
- `dotdrv_init` for the pump motor.

### 4.9 `green_house_iot_ar.xml` (19 blocks, AR runtime only)
Browser-side AR scene that subscribes to the same Adafruit IO feeds from 4.8 and renders them as 3D primitives.
- `ar_iotplatform_login`, then `async_loop`:
  - `ar_text_update('Tsoil', value)` — temperature/soil readings rendered as text.
  - `ar_graph_update('Ghist', 'soil', 'Soil History', 'time', 'pct')` — line graph.
  - `ar_scale_3('Bplant', x, y, z)` — plant model grows with light value.
  - `ar_set_color('Bplant', colour)` — color shifts with moisture.
- `ar_showhide_axes` toggles the reference frame.
- No Arduino hardware blocks; this file is paired with 4.8 not in code but in concept.

### 4.10 `door-lights.xml` (12 blocks)
Tiny program: `disable_upload` + `main_repeat` { if `read_input(34) < threshold` → `outputState(OUT1=23, HIGH)` else LOW } — a one-shot night-light using a digital relay or LED on OUT1.

## 5. Hardware wiring (consolidated)

| Subsystem | Pin | Used by |
|---|---|---|
| Arm base servo | OUT1=23 | surgeon, calibration, positions, arm-ball, sorting (flap), Namaste, door-lights |
| Arm shoulder servo | OUT2=26 | surgeon, calibration, positions, arm-ball, greenhouse (vent), Namaste |
| Arm elbow servo | OUT3=25 | surgeon, calibration, positions, arm-ball |
| Arm wrist servo | OUT4=5 | surgeon, calibration, positions, arm-ball, Namaste |
| Arm gripper servo | OUT5=27 | surgeon, calibration, positions, arm-ball |
| Pots | IN1=34, IN2=33, IN3=32, IN4=39 | teleop / calibration files |
| Pixy2 | sonar port @ 0x54 | sorting variants |
| Ultrasonic | sonar port | Namaste door |
| NeoPixel | OUT5 / OUT3 / etc | sorting, greenhouse, door-lights |
| dotDrv shield | OUT5 attach | greenhouse only |
| WiFi+MQTT | io.adafruit.com:1883 | greenhouse |
| AR runtime | browser JS | greenhouse-AR |

## 6. Patterns demonstrated
- **Live teleop**: `outservo(OUTx, math_mapinput(INy, low, high))` — the `surgeon-bot` minimum.
- **Teach-and-replay** via dedicated variables (`positions`) or via static arrays (cf. `ottoky-arm/arccos`).
- **Pixy2 color sorting**: `pixy_init(CCC mode)` + per-tick `pixy_updateblocks` + `pixy_ishasblockkind(<packed sig>)` gating a single-axis flap servo plus a NeoPixel indicator.
- **Ultrasonic-gated actuation**: `if (ultrasonic_read() < D) { sequence }`.
- **`disable_upload` for classroom-deployed builds** — locks the board so a held button B is required for re-flashing.
- **IoT publish-on-timer**: `timer_every` + `iot_isconnected` gate + `iotplatform_publish`.
- **AR companion file**: rendering the same MQTT feeds in a browser AR scene via `ar_iotplatform_*` and `ar_*` primitives in an `async_loop`.

## 7. Gotchas
- **Pixy and ultrasonic share the sonar port**: `ottoky-namaste-door` and the sorting variants cannot be merged into one program without re-purposing.
- **`disable_upload` locks the board.** To re-flash, the student must hold button B at power-on. Easy to forget.
- **NeoPixel `updateserialrgb` semantics**: once any file calls it, that pin's strip enters non-instant mode — `setserialrgb` won't show changes until a manual `updateserialrgb`. Most files here use auto-flush (no `updateserialrgb` block).
- **`disable_upload` on `surgeon-bot`** is absent — useful for an unlocked teaching demo.
- **`green_house_iot_ar` runs in the browser**, not on the Tokymaker — confusing if the student tries to upload it.
- **5-servo arm draws meaningful current** under load; the dotDrv shield is preferred for production, but this corpus mostly avoids it.

## 8. MCP authoring guidance
When the user describes a project that fits one of these archetypes, cite the matching file:
- "Robotic arm controlled by 4 knobs" → `surgeon-bot.xml`
- "Robotic arm that remembers positions" → `positions.xml`
- "Robotic arm that picks and places automatically" → `arm-ball-automatic-robot.xml`
- "Sort objects by color with a camera" → `camera-cap-sorting-yellow.xml` / `aes-camera-sorting.xml`
- "Door that opens when someone walks up" → `ottoky-namaste-door.xml`
- "IoT greenhouse with WiFi monitoring" → `green-house-_-iot.xml`
- "AR dashboard for sensor data" → `green_house_iot_ar.xml`
- "Light that turns on at night" → `door-lights.xml`
- "Calibrate servo trims" → `calibration.xml`

For each, the MCP should adopt the same pin map (OUT1..OUT5 for the arm joints, IN1..IN4 for pots) and the same OLED HUD convention (`print_screen` + `update_screen` per tick).

## 9. Variants table

| File | Archetype | Sensors | Vision | IoT | AR | Servo pins | dotDrv? |
|---|---|---|---|---|---|---|---|
| surgeon-bot | live teleop | pots | — | — | — | OUT1..OUT5 | no |
| calibration | teleop + HUD | pots | — | — | — | OUT1..OUT5 | no |
| positions | teach/replay | pots, buttons | — | — | — | OUT1..OUT5 | no |
| arm-ball-automatic-robot | auto state-machine | touch, buttons | — | — | — | OUT1..OUT5 | no |
| camera-cap-sorting-yellow | vision sorter | touch | Pixy CCC | — | — | OUT1 | no |
| aes-camera-sorting | vision sorter (multi-color) | touch | Pixy CCC | — | — | OUT1 | no |
| ottoky-namaste-door | proximity door | ultrasonic | — | — | — | OUT1, OUT2, OUT4 | no |
| green-house-_-iot | IoT monitor + vent | analog 4× | — | MQTT | — | OUT2 + M/S on shield | yes |
| green_house_iot_ar | AR dashboard | — | — | MQTT (AR) | yes | — | n/a |
| door-lights | LDR night-light | analog 1× | — | — | — | OUT1 (digital) | no |

## 10. Representative XML snippet
A self-contained Pixy color-sort branch from `camera-cap-sorting-yellow.xml`:
```xml
<block type="pixy_updateblocks">
  <next>
    <block type="controls_if">
      <value name="IF0">
        <block type="pixy_ishasblockkind">
          <value name="packedSig">
            <block type="math_number"><field name="NUM">10000</field></block>  <!-- sig 1 only -->
          </value>
        </block>
      </value>
      <statement name="DO0">
        <block type="outservo">
          <field name="output_number">23</field>      <!-- flap servo -->
          <value name="angle"><block type="math_number"><field name="NUM">30</field></block></value>
          <next>
            <block type="setserialrgb">
              <field name="pin">27</field>
              <value name="red"><block type="math_number"><field name="NUM">100</field></block></value>
              <value name="green"><block type="math_number"><field name="NUM">100</field></block></value>
              <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
              <value name="index"><block type="math_number"><field name="NUM">1</field></block></value>
            </block>
          </next>
        </block>
      </statement>
    </block>
  </next>
</block>
```
