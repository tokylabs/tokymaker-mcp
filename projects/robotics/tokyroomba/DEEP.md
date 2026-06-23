# TokyRoomba — Deep Dive

## 1. Overview
TokyRoomba is Ben's 254-block "vacuum-style" floor robot. Two design choices set it apart from the rest of the wheeled-robot batch:
1. **No motor shield** — four continuous-rotation servos on OUT1..OUT4 serve as wheels. Each wheel is commanded with one of three discrete "states" (1=full CW, 2=stop=90°, 3=full CCW). State 0 = uninitialised.
2. **Boot ceremony**: a Tokymaker-branded OLED splash + a 180-step sinusoidal "breathing" blue on the head NeoPixel, gated on the user pressing a gamepad button. Three boolean flags (`Init_Bool`, `PreStart_bool`, `Start_bool`) form an explicit start state machine.

After startup, gamepad buttons set per-servo states and sliders drive the on-head NeoPixel as a status light.

## 2. Mechanical model
- 4× continuous-rotation servos as wheels (placement: presumably two drive wheels + two caster-replacement or omni-style; not documented in XML, but the state combinations imply paired drive).
- Pairing observed in code:
  - `Servo1 + Servo4` move together for one motion axis (rotate).
  - `Servo2 + Servo3` move together for the other axis (forward/back).
  - A "spin" mode (buttons A/B) sets *all four* to the same direction — useful only if wheels are arranged radially (omni-wheel or Roomba-style holonomic).
- No drive shield, no encoders, no sonar. Open-loop teleop with pose hold.

## 3. Control architecture
Phases:
1. **Splash** (`Init_Bool=TRUE`): clear LED to 0,0,0; print "TokyRoomba 30C / Connect using v4 / And use the game pad"; init Servo1..4 states to 0.
2. **Trigger**: any of buttons A/B clicked → `Init_Bool=FALSE`, `PreStart_bool=TRUE`, run the 180-frame sin-breath blue.
3. **Pre-start one-shot** (`PreStart_bool`): clear screen, print "TokyRoomba / GO!", reset LED to 0,0,0, set `Start_bool=TRUE`.
4. **Run** (`Start_bool`): each loop tick:
   - LEFT(4)/RIGHT(5) → set Servo1_State / Servo4_State to (3,1) or (1,3) (rotate); ELSE both = 2 (stop).
   - DOWN(3)/UP(2) → set Servo2_State / Servo3_State to (1,3) or (3,1); ELSE both = 2.
   - A(0)/B(1) → set ALL four servo states to 1 or 3 (spin-in-place).
   - Then for each of the 4 servos, `TempVal = ServoX_State` and a 3-way `controls_if/elseif×2` writes 0/90/180 to the corresponding OUT pin.
   - Finally, `setserialrgb(pin 18, slider0*0.3, 0, slider1*0.3)` — sliders paint the head LED.

The state→angle indirection separates "what motion is requested" from "how to drive the servo", making it easy to add new motion combos without touching the `outservo` writes.

## 4. Block-by-block walkthrough
1. **Init vars** (top-level, before `main_repeat`): `Init_Bool=TRUE, PreStart_bool=FALSE, Start_bool=FALSE`.
2. **main_repeat → If Init_Bool**: print splash, init Servo states.
3. **If Init_Bool && (btn0 clicked OR btn1 clicked)**: clear Init, set PreStart, run `controls_repeat_ext × 180` with `TempVal = SIN(_cnt_) * 20` → `setserialrgb(18,1,0,0,TempVal)` (breathing blue).
4. **If PreStart_bool**: clear PreStart, set Start, redraw screen with "GO!" at size 3, reset LED.
5. **If Start_bool**:
   - rotation-axis if/elseif/else on pins 4,5.
   - forward-axis if/elseif/else on pins 3,2.
   - spin-mode if/elseif on pins 0,1 (sets all four states uniformly).
   - 4× state-decoder block (Servo1..4 → outservo 23/26/25/5).
   - `setserialrgb` slider mapping.

## 5. Hardware wiring
| Symbol | Pin | Role |
|---|---|---|
| OUT1 | 23 | Servo1 (wheel) |
| OUT2 | 26 | Servo2 (wheel) |
| OUT3 | 25 | Servo3 (wheel) |
| OUT4 | 5  | Servo4 (wheel) |
| Head NeoPixel | 18 | Status light |
| OLED | I2C 0x3D | Splash / "GO!" |
| Gamepad | BLE | Control source |

No dotDrv, no sonar/Pixy port use, no IoT, no Web App.

## 6. Patterns demonstrated
- **State-machine boot** with three booleans (`Init_Bool → PreStart_bool → Start_bool`) gating sections of the loop.
- **Continuous-rotation servos as drive motors** via 0/90/180 angle = full-CCW/stop/full-CW.
- **Indirection through a state variable** to decouple "decide motion" from "actuate servo".
- **Sinusoidal LED breathing** using `math_single SIN` over `repeat_counter`.
- **Sliders as live RGB output** (rather than as control inputs).
- **OLED splash + redraw** as a two-frame UI ("TokyRoomba / Connect…" → "TokyRoomba / GO!").

## 7. Gotchas
- Continuous-rotation servos must be **mechanically trimmed to stop at 90°** — if uncalibrated, "state 2" still creeps. There's no trim block here; the user must adjust the pots on the servos.
- The state `0` (uninitialised) is silently a no-op in the 3-way decoder — desirable here, but worth knowing.
- Pin 18 NeoPixel: `setserialrgb` setup forces `ledNum=1, index=1` for the on-head LED — values feed brightness 0..100, not 0..255. The `slider*0.3` factor caps brightness ≈ 30 %.
- `controls_repeat_ext` with 180 × `delay(5)` = ~900 ms boot lockout: nothing else updates during the breathing animation (screen, motors, etc.). Acceptable here because Init_Bool gates the rest of the program.
- No `disable_upload` — fine for a curriculum bot.
- All four servos share the firmware servo timer; very fast state changes can produce audible chatter on cheap servos.

## 8. MCP authoring guidance
To adapt:
- Swap continuous-rotation servos for DC motors on dotDrv: replace each `outservo` decoder with `output` + `outputState` blocks driving M1..M4, and add a `dotdrv_init`. The state values 1/2/3 map naturally to dir=true/power0/dir=false.
- Replace 3-state command set with proportional speed: feed `mapFloat(getSlider(...), 0, 100, 0, 100)` into `output` directly — but you lose the explicit "stop = state 2" mid-state.
- To swap to webApp control: replace each `isGamepadButtonPressing` with comparisons on `webApp_receive` vars (e.g. `cmd == 1`). Remember the 3-var, 0..255 cap.
- The boot-ceremony pattern is reusable as a "wait for pairing confirmation" mechanic on any BLE project — port `Init_Bool/PreStart_bool/Start_bool` verbatim.

## 9. Variants
Single file (`tokyroomba_v4_mar10.xml`). No siblings in this family.

## 10. Representative XML snippet
```xml
<block type="controls_repeat_ext">
  <value name="TIMES"><block type="math_number"><field name="NUM">180</field></block></value>
  <statement name="DO">
    <block type="delayms"><value name="delay_time">
      <block type="math_number"><field name="NUM">5</field></block></value>
      <next><block type="variables_set"><field name="VAR">TempVal</field>
        <value name="VALUE"><block type="math_arithmetic"><field name="OP">MULTIPLY</field>
          <value name="A"><block type="math_single"><field name="OP">SIN</field>
            <value name="NUM"><block type="repeat_counter"/></value></block></value>
          <value name="B"><block type="math_number"><field name="NUM">20</field></block></value>
        </block></value>
        <next><block type="setserialrgb"><field name="pin">18</field>
          <value name="blue"><block type="variables_get"><field name="VAR">TempVal</field></block></value>
          ...
```
