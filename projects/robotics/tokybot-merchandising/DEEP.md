# tokybot-merchandising — Deep Dive

## 1. Overview
Four small Tokybot programs centered on the merchandising / promo use case: a self-running shake demo to attract booth visitors, plus three remote-control variants for live demonstrations. All four share a 2-servo continuous-rotation drive base; one (`tokydroid_jiji_ok`) extends to a 4-servo articulated body. No motor shield — all direct OUTx servo drive.

## 2. Mechanical & electrical model
**Two-wheel chassis** (`tokybot_merchandising`, `remote`, `remote_slider_and_buttons`):
- Left wheel: continuous-rotation servo on **OUT4 = pin 5**.
- Right wheel: continuous-rotation servo on **OUT5 = pin 27**.
- Servo angle convention: 90 = stop, 0..89 = reverse, 91..180 = forward (or vice versa per servo orientation).

**Four-servo droid body** (`tokydroid_jiji_ok`):
- Servos on OUT1=23, OUT2=26, OUT3=25, OUT4=5 — head pan, head tilt, arm sweep, body twist (or similar articulation).

Inputs:
- Touchpads TP1=12, TP2=14 (touchpad teleop).
- BLE gamepad: sliders A=0, B=1; D-pad UP/DOWN/LEFT/RIGHT and buttons A/B.
- Analog inputs IN5=35, IN4=39 used by `tokybot_merchandising` and `remote_slider_and_buttons` for an auxiliary pot or sensor (likely a light or sound sensor on the merchandising rig to trigger shakes when foot-traffic passes).

OLED 0x3D is present on all four; the slider remote draws a joystick circle.

No dotDrv, no ultrasonic, no Pixy, no WiFi, no Ottoky API.

## 3. Architecture

### 3a. `tokybot_merchandising.xml` — autonomous shake loop
```
main_repeat:
  amplitude = math_map(read_input(IN5), 0, 100, 0, 40)
  phase = repeat_counter
  outservo(OUT4, 90 + amplitude * sin(phase))   # left wheel oscillates
  outservo(OUT5, 90 - amplitude * sin(phase))   # right wheel oscillates inverse
  # OLED: draw a circle indicating amplitude
```
Pure sensor-driven oscillation: when more activity is sensed on IN5, the robot shakes harder. Booth-friendly because it never stops "doing something".

### 3b. `remote.xml` — touchpad teleop
```
main_repeat:
  if (istouchclicked(TP1)) -> outservo(OUT4, FAST_FWD); outservo(OUT5, FAST_FWD)   # forward
  if (istouchclicked(TP2)) -> outservo(OUT4, REVERSE); outservo(OUT5, REVERSE)     # back
  # plus left/right via other touch combinations
```
31 blocks. Minimal teleop scaffolding for users without a BLE gamepad.

### 3c. `remote_slider_and_buttons.xml` — BLE gamepad differential drive
```
main_repeat:
  fwd = math_mapinput(SliderA, -50, 50)        # -50 reverse, +50 forward
  turn = math_mapinput(SliderB, -50, 50)        # -50 left, +50 right
  left_wheel = clamp(90 + fwd + turn, 0, 180)
  right_wheel = clamp(90 + fwd - turn, 0, 180)
  outservo(OUT4, left_wheel)
  outservo(OUT5, right_wheel)
  # OLED: clear → draw joystick dot at (mapped sliderA, sliderB) → update
  if (isTouchClicked(TP1 / TP2 / TP3)) -> trim adjustments
```
107 blocks. The most polished remote in the family, with on-screen joystick visualization and trim controls.

### 3d. `tokydroid_jiji_ok.xml` — finished 4-servo demo
```
main_repeat:
  if (gamepad UP pressing) -> dance_forward
  if (gamepad DOWN pressing) -> dance_back
  # ...
procedures_defnoreturn dance_forward:
  controls_repeat_ext (5 times):
    outservo(OUT1, A1); outservo(OUT2, A2); outservo(OUT3, A3); outservo(OUT4, A4); delayms(150)
    outservo(OUT1, A1'); outservo(OUT2, A2'); ...; delayms(150)
```
70 blocks. Demo-friendly precomposed dance routines driven by gamepad buttons.

## 4. Block-by-block walkthrough (per file)

### 4.1 `tokybot_merchandising.xml`
- `main_repeat`:
  - `read_input(IN5=35)` → `math_map(0, 100, 0, 40)` → amplitude variable.
  - Two `outservo` writes to OUT4 and OUT5 with opposed sine-like offsets (using `math_arithmetic` on `read_input(IN4=39)` to set the phase — IN4 functions as a slow phase clock).
  - `clear_screen` → `screen_setcursor(64, 32)` → `screen_drawcircle(amplitude)` → `update_screen` (visual amplitude indicator).

### 4.2 `remote.xml`
- `main_repeat` with `controls_if` chain on `istouchclicked` for TP1/TP2.
- Each branch does a pair of `outservo` writes and stops (no `delayms`, no hold).
- Speed is set by hard-coded constants; no slider input.

### 4.3 `remote_slider_and_buttons.xml`
- Setup reads gamepad sliders implicitly (no init block needed; `GamepadSliderInput` is auto-bound).
- `main_repeat`:
  - Compute `left = math_map(GamepadSliderInput(A), 0, 100, ...) + math_map(GamepadSliderInput(B), 0, 100, ...)`.
  - Same for `right` with opposite turn term.
  - Two `outservo` calls.
  - OLED visualization: `clear_screen` → `screen_settextsize(1)` → `print_screen("L:" + left)` → `screen_println` → `print_screen("R:" + right)` → optionally `screen_drawcircle` at joystick position → `update_screen`.

### 4.4 `tokydroid_jiji_ok.xml`
- Setup is empty.
- `main_repeat` with a chain of `controls_if` on `isGamepadButtonPressing(UP/DOWN/LEFT/RIGHT/A/B)`. Each branch invokes a precomposed `controls_repeat_ext` of paired `outservo` writes with `delayms` separators — that is, a hard-coded animation per button.
- `math_arithmetic` is used inside the angle expressions to add small offsets from a base pose.

## 5. Hardware wiring

| File | OUT4 (5) | OUT5 (27) | OUT1 (23) | OUT2 (26) | OUT3 (25) | Touchpads | Gamepad |
|---|---|---|---|---|---|---|---|
| tokybot_merchandising | left wheel | right wheel | — | — | — | — | — |
| remote | left wheel | right wheel | — | — | — | TP1, TP2 | — |
| remote_slider_and_buttons | left wheel | right wheel | — | — | — | TP1, TP2, TP3 (trim) | sliders A, B |
| tokydroid_jiji_ok | body servo 4 | — | head/arm 1 | head/arm 2 | head/arm 3 | — | UP/DOWN/LEFT/RIGHT/A/B |

Note `tokydroid_jiji_ok` does not use OUT5; the chassis is articulated, not wheeled.

## 6. Patterns demonstrated
- **Continuous-rotation servo as a wheel motor**: 0..180° = speed/direction, 90° = stop. Avoids the need for the dotDrv shield for simple 2-wheel bots.
- **Differential drive math**: `left = base + forward + turn`, `right = base + forward - turn`, then clamp to 0..180.
- **BLE sliders as analog joystick channels**: `GamepadSliderInput` returns 0..100 just like an analog input; `math_mapinput` re-centers it.
- **OLED joystick visualization**: `screen_drawcircle` at a mapped (x,y) from the two sliders gives users immediate feedback that the BLE link is alive.
- **Touchpad-as-button-row teleop**: TP1=fwd, TP2=back, double-touch combos for turns — useful when no gamepad is paired.
- **Pre-recorded animation procedures**: each gamepad button is wired to a small `controls_repeat_ext` of `outservo`+`delayms` pairs. Cheap and demo-friendly.
- **Autonomous "attract" loop**: oscillate two wheels with opposed phase, amplitude driven by ambient sensor. Booth-ready.

## 7. Gotchas
- **Continuous-rotation servo center is not always 90°** — each servo has a stop trim. The `remote_slider_and_buttons` trim feature exists for this reason.
- **OUT5 is used as a wheel here, not as the dotDrv attach.** Adding a motor shield to any of these programs requires moving the wheel servo off OUT5 first.
- **BLE gamepad sliders share channels with `webApp_receive`** — limit 3 receive vars, 0..255 ints. Don't combine gamepad teleop with Web App typed bridge in the same program.
- **No `dotdrv_init`** — these are all direct-drive. Don't merge with a Tokypet/Ottoky-shield program without re-wiring.
- **`outservo` clamps angles to 0..180**: math producing 200 or -10 silently saturates, masking joystick math bugs.
- **`tokydroid_jiji_ok`** uses hard-coded poses — robots with different mechanical builds will need each pose retrimmed.

## 8. MCP authoring guidance
- For "a robot I can drive with my phone / gamepad": start from `remote_slider_and_buttons.xml`. Adapt servo pins to the user's wiring; the differential-drive math is reusable.
- For "a robot that does something on its own at a booth": start from `tokybot_merchandising.xml`. Replace the `read_input` source with whatever ambient sensor the user has (LDR, microphone level, ultrasonic).
- For "a robot that dances when I press buttons": start from `tokydroid_jiji_ok.xml`. Each `controls_if` on a gamepad button gets its own animation procedure.
- For "a robot that just goes" (no remote): the minimum is `tokybot_merchandising`. Or hand-code with `outservo(OUT4, 110)` + `outservo(OUT5, 70)` to drive straight.
- Always use **continuous-rotation servo** wiring (90° = stop) for wheel motors unless the user explicitly says they have a motor shield.

## 9. Variants table

| File | Drive | Input | OLED viz | Procedures |
|---|---|---|---|---|
| tokybot_merchandising | 2 wheels | analog ambient (IN5, IN4) | amplitude circle | — |
| remote | 2 wheels | touchpads | — | — |
| remote_slider_and_buttons | 2 wheels | gamepad sliders + touch trim | joystick HUD + L/R numeric | — |
| tokydroid_jiji_ok | 4 articulation servos | gamepad D-pad + A/B | — | per-button animation procs |

## 10. Representative XML snippet
The differential-drive core from `remote_slider_and_buttons.xml`:
```xml
<block type="variables_set">
  <field name="VAR">forward</field>
  <value name="VALUE">
    <block type="math_mapinput">
      <field name="input_number">0</field>            <!-- slider A -->
      <field name="min">-50</field><field name="max">50</field>
    </block>
  </value>
  <next>
    <block type="variables_set"><field name="VAR">turn</field>
      <value name="VALUE">
        <block type="math_mapinput">
          <field name="input_number">1</field>        <!-- slider B -->
          <field name="min">-50</field><field name="max">50</field>
        </block>
      </value>
      <next>
        <block type="outservo">
          <field name="output_number">5</field>       <!-- OUT4 left wheel -->
          <value name="angle">
            <block type="math_arithmetic"><field name="OP">ADD</field>
              <value name="A"><block type="math_number"><field name="NUM">90</field></block></value>
              <value name="B">
                <block type="math_arithmetic"><field name="OP">ADD</field>
                  <value name="A"><variables_get>forward</variables_get></value>
                  <value name="B"><variables_get>turn</variables_get></value>
                </block>
              </value>
            </block>
          </value>
          <next>
            <block type="outservo">
              <field name="output_number">27</field>  <!-- OUT5 right wheel -->
              <value name="angle">
                <block type="math_arithmetic"><field name="OP">ADD</field>
                  <value name="A"><block type="math_number"><field name="NUM">90</field></block></value>
                  <value name="B">
                    <block type="math_arithmetic"><field name="OP">MINUS</field>
                      <value name="A"><variables_get>forward</variables_get></value>
                      <value name="B"><variables_get>turn</variables_get></value>
                    </block>
                  </value>
                </block>
              </value>
            </block>
          </next>
        </block>
      </next>
    </block>
  </next>
</block>
```
