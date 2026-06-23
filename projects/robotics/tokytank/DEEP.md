# TokyTank — Deep Dive

## 1. Overview
TokyTank is a tracked vehicle where the "tracks" are continuous-rotation servos on the dotDrv motor shield (S1/S2). On top of the chassis sit a 2-DOF head (S5/S6) aimed by gamepad sliders and a single-DOF claw (S7) that the operator opens or closes incrementally. Compared to the canonical "motors-on-dotDrv" pattern (see metal-body-remote-robot, space-camp-rover), this design uses **only servos** through the shield — useful when DC gearmotor torque isn't required and you want unified actuation through `dotServoSet`.

## 2. Mechanical model
- **Drive (tracks):** two continuous-rotation servos. State convention:
  - 90° = stop
  - 0° = full "negative"
  - 180° = full "positive"
  - Forward sets one servo to 0 and the opposite to 180 because the two are mirror-mounted on either side of the chassis. Spin/rotate sets both to the same extreme (both go "same hand", giving a Z-axis rotation).
- **Head:** standard servos at S5 (yaw 0..180) and S6 (pitch 0..180). The slider→servo mapping is straight 0..180 with no inversion (compare grua where boom is inverted).
- **Claw:** S7 servo driven by a *position variable* `claw` initialized to 90; A/B nudge it ±0.1° per tick. Bounds: 48 ≤ claw ≤ 140.
- No DC motors, no sonar, no display.

## 3. Control architecture
Three independent control branches:
1. **Tracks** — single `controls_if elseif×3 else` on pins 3 (FWD), 2 (BWD), 4 (LEFT), 5 (RIGHT). Else → both servos to 90° = stop. Branches are mutually exclusive: first-match wins.
2. **Claw** — two separate `controls_if`s on pins 0 and 1, each writing S7 = `claw` then nudging `claw` toward its bound if not yet at it, and printing the new value to the console. Holding the button ramps the claw smoothly; releasing freezes it.
3. **Head with change detector** — `horizontal` and `vertical` are mapped from sliders every tick. Compared to `prev_horiz` / `prev_vertical` (set in setup from the same mapping); if either NEQ, `GAMEPAD` becomes true. While `GAMEPAD` is true, S5/S6 are written every tick. (Note: the program never resets `GAMEPAD` to false or updates `prev_*` in the loop — so it latches true after the first slider move, then writes every tick thereafter. The detector mostly serves to defer initial writes until the user actually touches a slider.)

## 4. Block-by-block walkthrough
**Setup (top-level chain):**
1. `disable_upload` — protects firmware (hold button B at boot to reflash).
2. `dotdrv_init battery=2 port=5` (7.4 V).
3. `horizontal=54, vertical=54, claw=90`.
4. `outservo S5=horizontal, S6=vertical` (initial pose).
5. `GAMEPAD=false`.
6. `prev_horiz = mapFloat(slider0,0,100,0,180)` and `prev_vertical = mapFloat(slider1,0,100,0,180)`.

**`main_repeat`:**
- Track if/elseif/else block (see §3.1).
- Claw open branch (pin 0): `outservo S7=claw; if (claw < 140) claw += 0.1; consolePrint(...);`.
- Claw close branch (pin 1): mirrored with -0.1 and lower bound 48.
- `horizontal = mapFloat(slider0,...)`, `vertical = mapFloat(slider1,...)`.
- `if (vertical != prev_vertical OR horizontal != prev_horiz) GAMEPAD = true`.
- `if (GAMEPAD) outservo S5=horizontal, S6=vertical`.

## 5. Hardware wiring
| Symbol | dotDrv id | Role |
|---|---|---|
| S1 | 60 | Left track (continuous-rotation servo) |
| S2 | 61 | Right track |
| S5 | 64 | Head horizontal |
| S6 | 65 | Head vertical |
| S7 | 66 | Claw |
| dotDrv port | OUT5 | Shield |
| Battery | 2 | 7.4 V |

## 6. Patterns demonstrated
- **Continuous-rotation servo "tank" on dotDrv** (vs TokyRoomba: same idea, but on native OUTx pins without the shield).
- **Single elseif chain with explicit else** as a stop fallback (cleaner than the 4-way AND-of-NOTs idle detector in grua).
- **Incremental position variable + bounds + consolePrint** to teach servo position from a button — easy lesson for students.
- **Change-detector latch on slider input** (`prev_*` compared to `current`) — common idiom when you don't want servo chatter from analog noise. Note the lack of `prev` update keeps it as a one-shot latch rather than a tick-by-tick diff.
- **`disable_upload` for safety** in deployed/loaned hardware.

## 7. Gotchas
- Calibration of the two track servos is critical — if either drifts at 90° the bot creeps.
- Battery=2 (7.4 V) is fed to the servos via the shield's BEC; ensure servo current draw is within BEC spec — under heavy load, brown-outs reset the board.
- The `GAMEPAD` latch never resets, so the head writes every tick after the first slider movement; this is fine for the head but if you copy the pattern to a noisy actuator you may want to also update `prev_*` and reset the flag.
- `dotServoSet` clamps to 0..180 — feeding `claw=48..140` is safe; if you raise the upper bound past 180 it silently clips.
- `consolePrint` emits the WA-like prefix path; if you also use Web App typed bridge, mind that webApp_send shares this channel.
- `disable_upload` is **enabled** here — students must hold button B at power-on to upload new code or they'll appear "bricked".

## 8. MCP authoring guidance
To adapt this to a new tracked chassis:
- Re-trim the continuous-rotation servos so that `dotServoSet(0,90)` truly stops them; otherwise the else-branch will creep.
- If swapping to DC gearmotors on M1..M4, replace `outservo` with `output`/`outputState` blocks and convert 0/180 to direction-true/false + power.
- The claw bounds (48 / 140) are mechanical limits — measure your gripper's actual safe travel before copying. Same for the head if its range is constrained by the body shell.
- The slider change-detector latch is a stylistic choice; if your servos are noiseless and you want absolute responsiveness, write S5/S6 every tick unconditionally and drop the `GAMEPAD` boolean.
- To swap control to webApp typed bridge: replace `isGamepadButtonPressing` with comparisons on a `webApp_receive`-bound command int, and replace sliders with the same vars (remember the 3-var, 0..255 cap that's shared with the gamepad).

## 9. Variants
Single file (`tokytank-15-11-2022.xml`). No siblings.

## 10. Representative XML snippet
```xml
<block type="dotdrv_init"><field name="battery">2</field><field name="port">5</field></block>
<block type="main_repeat"><statement name="repeat_code">
  <block type="controls_if"><mutation elseif="3" else="1"/>
    <value name="IF0"><block type="isGamepadButtonPressing"><field name="pin">3</field></block></value>
    <statement name="DO0">
      <block type="outservo"><field name="output_number">60</field>
        <value name="angle"><block type="math_number"><field name="NUM">0</field></block></value>
        <next><block type="outservo"><field name="output_number">61</field>
          <value name="angle"><block type="math_number"><field name="NUM">180</field></block></value>
        </block></next>
      </block>
    </statement>
    ...
  </block>
</statement></block>
```
