# ottoky-walker — Deep Dive

## 1. Overview
This family is the historical record of every Ottoky-style walker built on Tokymaker: a 4-servo bipedal "Otto" robot, sometimes augmented with wheels (4 DC motors on a dotDrv motor shield), an OLED face, an 8x8 matrix mood face, a head NeoPixel, a Pixy2 camera, a buzzer, and an MQTT pomodoro timer. The 20 files in this family span four authoring eras and roughly three complexity tiers:

- **Tier 1 — Pure animation / minimal hardware** (`ottoky-eye`, `ottoky-2eyes`, `ottoky-lite`, `robot-ottoky-car-granadabot`): OLED face only, or 2 servos hand-driven from analog inputs. Useful as didactic minima.
- **Tier 2 — Hand-coded gait** (`ottoky.xml`, `tokyotto3`, `tokyotto_walk`, `ottoky_v4`, `ottoky-simple`, `ottoky_emotions_motorshield_6`): walks via explicit `outservo` + `delayms` loops, no Ottoky library.
- **Tier 3 — Full robot** (`otto_v2`, `ottoky-ben*`, `ottoky-wheels-pomodoro-+-gamepad-+-arm`): walker plus camera, IoT, NeoPixel, gamepad, OLED face.

`ottoky-ben-modified` is the only file in the family that actually uses the canonical Ottoky API (`ottoky_init` + `ottoky_move`); every other walker hand-codes the gait — which is an important authoring signal for the MCP.

## 2. Mechanical & electrical model
The biped has four servos: `leftKnee`, `rightKnee`, `leftFoot`, `rightFoot`. Two wiring conventions are present:

- **Direct OUTx mode** (no shield): servos on OUT1=23, OUT2=26, OUT3=25, OUT4=5; sometimes OUT5=27 for an extra arm/head servo. `ottoky_init` block with `port=0` would map exactly to these four pins; in practice these files set servos one-by-one with raw `outservo` blocks.
- **dotDrv motor shield mode** (`OTTOKY_MOTORSHIELD`): shield attached on OUT5, biped servos drive S1..S4 (logical pins 60..63) via `dotServoSet`. Wheeled variants reuse the same 60..63 range for M1..M4 motors. `dotdrv_init` (`battery` setting 1=3.7V, 2=7.4V, 3=12V, `port`=OUT5) is always present in this mode.

Wheeled variants (`ottoky-wheels-*`) carry four motors (M1..M4) and use `output`/`outputState` against pins 60..63 directly — they are technically a "rover" topology layered over the same dotDrv driver.

The OLED face occupies the I2C bus (0x3D, shared startScreen). Mood faces use either preset images (`screen_paint_image`, types 0..N), drawn primitives (eyes via `screen_drawcircle`/`screen_fillcircle` with a moving iris), or the 8x8 matrix renderer (`screen_draw_matrix8` and `matrix_set_all` + `matrix_get`).

## 3. Architecture
Three architectural shapes recur:

**a. Direct-drive gait loop** (`tokyotto_walk`, `ottoky.xml`, `ottoky_v4`):
```
main_repeat:
  controls_repeat_ext (N steps):
    outservo OUT1, angle_a; outservo OUT2, angle_b; delayms 100;
    outservo OUT1, angle_c; outservo OUT2, angle_d; delayms 100;
  playtone OUT5, freq;        (optional buzzer)
```
The four servo angles are precomputed step pairs that produce a forward/backward/turn motion. Tempo is controlled by the `delayms` between phases.

**b. `ottoky_init` + `ottoky_move`** (`ottoky-ben-modified` only): two block calls do everything. `ottoky_init` runs `outAddServo(23/26/25/5)` (port=0) or sets `OTTOKY_MOTORSHIELD` (port=1) and emits `ottoky_init(lk, rk, lf, rf)` with trim values 70..110. `ottoky_move(action, speed)` then runs `ottoky_walk(action, speed)` with actions 0=forward, 1=backward, 2=turnLeft, 3=turnRight at speed 1..10. Timer slots 0 and 1 are silently reserved.

**c. Event-driven super-loop** (`ottoky-ben`, `otto_v2`, `ottoky-wheels-pomodoro-+-gamepad-+-arm`):
```
main_repeat:
  if (touchpad TP1 clicked) -> walk forward (gait sequence)
  if (touchpad TP2 clicked) -> turn / dance
  if (button A clicked)     -> change face on screen
  if (pixy_updateblocks; pixy_ishasblockkind(yellow)) -> chase
  if (timer_every 25 minutes) -> pomodoro publish to MQTT
  update_screen
```
Each branch executes a short servo phrase synchronously, blocking the loop. `timer_every` blocks return Boolean and act as event sources — note that timer IDs 0/1 are reserved for Ottoky, so the first user-side `timer_every` is ID 2.

## 4. Block-by-block walkthrough (clusters)

### 4a. The "eyes" cluster (`ottoky-eye`, `ottoky-2eyes`, `otto_v2`'s eye procedure)
Stores eye geometry in variables (`eye_x_left`, `eye_y_left`, `iris_x_*`, `iris_radius`, `eye_radius`), reads two analog inputs (typically IN1=34, IN3=32) to compute pupil offset via `math_map`, then renders with `screen_drawcircle`/`screen_fillcircle` on each tick. `otto_v2` extends this to a full face: eyes plus mouth (rectangle drawn from `mouth_centerX/Y/width/height`), all wrapped in `procedures_defnoreturn` blocks.

### 4b. The "gait" cluster (`tokyotto*`, `ottoky.xml`, `ottoky_v4`)
A `controls_repeat_ext` loop running 4-8 servo phases. Each phase is a fixed (OUT1..OUT4 angle) tuple; angles are 70..110 (the legal Ottoky trim range). Buzz notes via `playtone(OUT5, hz)` and `muteout(OUT5)` punctuate transitions. `tokyotto3` adds `if (ultrasonic_read() < 20) -> reverse` for obstacle avoidance.

### 4c. The "wheels" cluster (`ottoky-wheels-*`)
`dotdrv_init(battery=2, port=27)` then four `outputState`/`output` blocks driving M1..M4 (60..63). Touch pads TP1/TP2 toggle forward/turn; sliders A/B from the BLE gamepad map to differential motor speeds via `math_mapinput(SliderA, 0, 100)` → `dotMotorSpeed`.

### 4d. The "pomodoro" mega-program (`ottoky-wheels-pomodoro-+-gamepad-+-arm`)
Combines: WiFi (`wifi_set`), MQTT login (`iotplatform_login` → io.adafruit.com:1883), publish (`iotplatform_publish`), `iot_isconnected` gating, `timer_every` for 25-minute work / 5-minute break, gamepad teleop (`isGamepadButtonPressing` UP/DOWN/LEFT/RIGHT mapped to motor commands), an arm servo on OUT1=23, NeoPixel mood ring (`setserialrgb`, `clrserialrgb`), and `screen_println` UI lines. Demonstrates the full cap of a Tokymaker program.

### 4e. The "vision" branch (`otto_v2`)
`pixy_init(addrLast=4, mode=CCC)`, `pixy_setlamp(1,0)`, `pixy_setled(0,0,100)`, then per tick: `pixy_updateblocks` → `pixy_getblocksnum` → loop over `pixy_getblockattr(i, 10/11/12/13)` to find largest enemy-colored block, then drive servos toward its X coordinate. `pixy_ishasblockkind` packs signature into the 5-octal-digit format.

### 4f. The "emotional matrix face" cluster (`ottoky_emotions_motorshield_6`, `ottoky-simple`, `robot-ottoky-car-granadabot`)
Stores 8x8 face bitmaps in the global matrix via `matrix_set_all` (the 64-checkbox UI). `matrix_get(row, col)` reads pixels to scroll or invert them. Multiple faces are swapped by emotion state; rendering goes through `screen_draw_matrix8` (8-row, 16-col bitmap to OLED).

## 5. Hardware wiring (consolidated)

| Subsystem | Pin / Bus | Files |
|---|---|---|
| Biped leftKnee servo | OUT1=23 or S1=60 | all walkers |
| Biped rightKnee servo | OUT2=26 or S2=61 | all walkers |
| Biped leftFoot servo | OUT3=25 or S3=62 | all walkers |
| Biped rightFoot servo | OUT4=5 or S4=63 | all walkers |
| Extra arm/head servo | OUT5=27 or S5=64 | `ottoky_v4`, `ottoky.xml`, pomodoro, `ottoky-wheels-pomodoro-+-gamepad-+-arm` |
| Buzzer / tones | OUT5=27 | `tokyotto*`, `ottoky.xml`, `ottoky_v4` |
| Wheel motors M1..M4 | dotDrv 60..63 on OUT5 | `ottoky-wheels-*`, `ottoky-control` |
| OLED I2C | 0x3D | all face files |
| Head NeoPixel | pin 18 (single LED) | mood files |
| External NeoPixel strip | OUT5 or another OUTx | `ottoky-wheels-3`, pomodoro |
| Touchpads | TP1=12, TP2=14, TP3=13 | teleop files |
| Buttons | A=0, B=1 | mode switches |
| Ultrasonic | sonar port (`setHeadPort(0)`) | `tokyotto3` |
| Pixy2 | sonar port (`setHeadPort(1)`), addr 0x54 | `otto_v2` |
| WiFi + MQTT | io.adafruit.com:1883 | pomodoro |

## 6. Patterns demonstrated
- **`ottoky_init` + `ottoky_move` shortcut** — high-level Ottoky API, single canonical use in `ottoky-ben-modified`.
- **Hand-coded gait via `outservo` + `delayms`** — dominant pattern; teaches the gait but bypasses the firmware Ottoky helpers entirely.
- **Phase-pair stepping** — each `controls_repeat_ext` iteration writes two `outservo` quadruples, advancing the biped one step. Angles are 70..110 to stay within trim.
- **Touch/gamepad event dispatch** — `isTouchClicked` / `isGamepadButtonPressing` chains directly inside `main_repeat` as `controls_if` branches; each branch is a short, blocking servo phrase.
- **Pomodoro + IoT composition** — uses `timer_every` (with timer IDs > 1 to avoid Ottoky reservation) to gate publishes; gates on `iot_isconnected` before publish.
- **Pixy color-tracking** — `pixy_updateblocks` once per tick, then `pixy_ishasblockkind(packed_signature)` followed by `pixy_getblockattr(1, 10)` (X) to steer.
- **OLED face composition** — split into a `procedures_defnoreturn` per visual element (eye, mouth, mood), called from `main_repeat`, ending with `update_screen`.
- **dotDrv shield abstraction** — pins 60..63 (motors) and 60..67 (servos) all share the same OUT5 attachment; `dotdrv_init` is the gate.

## 7. Gotchas
- **Ottoky timer IDs 0/1 reserved** — even when `ottoky_init` is not used directly, having `#include "ottoky.h"` (implied by any ottoky_* block) consumes timer 0/1. User `timer_every` blocks start from ID 2; total cap 12.
- **Output value < 60 vs ≥ 60** — direct OUTx (5/23/25/26/27) and motor-shield S1..S8 (60..67) look identical in the dropdown but route through different firmware paths (`outWriteServo` vs `dotServoSet`).
- **`dotdrv_init` must precede any M/S block** — many of these files place it as the first child of `main_repeat`'s setup region; missing it means servos won't move at all on the shield.
- **OUT5 is contested** — used for buzzer (`playtone`), arm servo, motor shield port, and sometimes NeoPixel strip. Pick one role per program.
- **Pixy and ultrasonic are mutually exclusive** — they share the sonar port (head port 0 vs 1). `otto_v2` (Pixy) cannot also call `ultrasonic_read`.
- **Hand-coded gaits don't soft-start** — direct `outservo` writes can cause servo jerk on power-up; see the `ottoky-face-servo` family for soft-start/EMA technique.

## 8. MCP authoring guidance
When generating a new Ottoky walker:
1. **Decide topology first.** Direct-servo on OUT1..OUT4 (simpler, no extra hardware) or dotDrv shield (more headroom, also gets you wheels). Encode this choice in the project description and emit either no `dotdrv_init` or `dotdrv_init(battery, OUT5)` accordingly.
2. **Prefer the canonical Ottoky API** for new programs: emit `ottoky_init(lk, rk, lf, rf, port)` once, then `ottoky_move(action, speed)` in `main_repeat`. Trim defaults: 90/90/90/90; allow 70..110.
3. **For hand-coded gaits**, use a 4-phase step (left-up, left-forward, right-up, right-forward) with `delayms(80..150)` between phases; keep angles in 70..110.
4. **Face animation should live in a `procedures_defnoreturn`** called every tick after the gait, and end the procedure with `update_screen`.
5. **Sensor branches** go inside `main_repeat` as `controls_if` chains, each invoking a small move (forward, back, turn) and then continuing.
6. **For multi-system programs**, gate IoT publishes on `iot_isconnected`, and use timer IDs ≥ 2.

## 9. Variants table

| Cluster | Files | Behavior | Key diagnostic |
|---|---|---|---|
| Minimal eye/face | `ottoky-eye`, `ottoky-2eyes`, `otto_v2` (eye proc) | OLED face animation only | no `outservo`, just `screen_*` |
| Hand-coded gait | `tokyotto*`, `ottoky.xml`, `ottoky_v4` | Pure servo dance loop | `outservo` + `delayms` + buzzer |
| Canonical Ottoky | `ottoky-ben-modified` | `ottoky_init` + `ottoky_move` | only file with these blocks |
| Hand-coded + face | `ottoky-ben`, `ottoky_ben_2021112_*` | Walk + OLED text/face | dotDrv + direct OUTx servos |
| Wheeled rover | `ottoky-wheels-simple*`, `ottoky-wheels-3` | M1..M4 via dotDrv, touch teleop | M-pins 60..63, no servos |
| Pomodoro mega | `ottoky-wheels-pomodoro-+-gamepad-+-arm` | wheels + arm + IoT + NeoPixel + gamepad | WiFi+MQTT+gamepad+timer_every |
| Vision walker | `otto_v2` | Pixy2 enemy chase + walking | `pixy_*` blocks |
| Emotional face | `ottoky_emotions_motorshield_6`, `ottoky-simple`, `robot-ottoky-car-granadabot` | matrix-LED mood + walking | `matrix_set_all` + `screen_draw_matrix8` |
| Sensor-aware walker | `tokyotto3` | walks + ultrasonic obstacle stop | `ultrasonic_read` + reverse branch |
| Arm-only demo | `ottoky-arm-motorshield-1`, `ottoky-control` | single servo or remote | `dotdrv_init` + small `outservo` set |
| Pure 2-servo | `ottoky-lite` | analog-input-controlled servos | 10-block follower |

## 10. Representative XML snippet
From `ottoky-ben-modified.xml` — the canonical Ottoky walker pattern (only file in family that uses it):
```xml
<block type="ottoky_init">
  <field name="leftKnee">90</field>
  <field name="rightKnee">90</field>
  <field name="leftFoot">90</field>
  <field name="rightFoot">90</field>
  <field name="port">0</field>            <!-- 0=OUT1..4, 1=motor shield S1..4 -->
  <next>
    <block type="main_repeat">
      <statement name="repeat_code">
        <block type="controls_if">
          <value name="IF0"><block type="istouchclicked">
            <field name="pin">12</field>  <!-- TP1 -->
          </block></value>
          <statement name="DO0">
            <block type="ottoky_move">
              <field name="action">0</field>  <!-- 0=forward -->
              <field name="speed">5</field>
            </block>
          </statement>
        </block>
      </statement>
    </block>
  </next>
</block>
```
And from `tokyotto_walk.xml` — the hand-coded gait equivalent (more typical of the corpus):
```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="controls_repeat_ext"><value name="TIMES">
      <block type="math_number"><field name="NUM">4</field></block></value>
      <statement name="DO">
        <block type="outservo">
          <field name="output_number">23</field><!-- OUT1 leftKnee -->
          <value name="angle"><block type="math_number"><field name="NUM">110</field></block></value>
          <next><block type="outservo">
            <field name="output_number">26</field><!-- OUT2 rightKnee -->
            <value name="angle"><block type="math_number"><field name="NUM">70</field></block></value>
            <next><block type="delayms">
              <value name="ms"><block type="math_number"><field name="NUM">120</field></block></value>
            </block></next>
          </block></next>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
