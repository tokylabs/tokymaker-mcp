# TokyTank
**Topic:** robotics-wheels · **Secondary:** controllers-gamepad · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

## Objective
Tracked-vehicle (tank-style) robot driven by 4 servos on the dotDrv shield: **two pairs of continuous-rotation servos** at S1/S2 act as left/right tracks, plus S5/S6 for a 2-DOF head and S7 for a claw. Buttons select discrete drive-vectors (each setting both track servos to fixed extremes); sliders aim the head; A/B incrementally open/close the claw with on-board limits and `consolePrint` debug.

## Hardware required
- Tokymaker + **dotDrv motor shield** (OUT5, battery 2 = 7.4 V).
- Servos on shield:
  - S1 (id=60) + S2 (id=61) — left + right tracks (continuous-rotation).
  - S5 (id=64) — head horizontal.
  - S6 (id=65) — head vertical.
  - S7 (id=66) — claw.
- BLE gamepad.
- `disable_upload` is enabled — hold button B at power-on to allow flashing.

## Control surface
Gamepad. Drive uses `controls_if/elseif×3/else` on pins 3/2/4/5:
- pin 3 → S1=0, S2=180 (forward, both tracks "CCW"-aligned)
- pin 2 → S1=180, S2=0 (backward)
- pin 4 → S1=0, S2=0 (rotate left)
- pin 5 → S1=180, S2=180 (rotate right)
- else → S1=90, S2=90 (stop)

Then a "claw open" branch on pin 0: increment `claw += 0.1` while `claw < 140`, write to S7, `consolePrint("claw: <value>")`. Pin 1 mirrors with `claw -= 0.1` and lower-bound 48.

Finally a **change-detector** on sliders: compare current mapped slider values with `prev horiz`/`prev vertical`; if either changed, set `GAMEPAD=true` and write S5/S6. This avoids fighting servo jitter when the sliders are idle.

## Key blocks used
`disable_upload`, `dotdrv_init`, `outservo`, `math_mapinput` (sliders), `isGamepadButtonPressing`, `controls_if` (elseif×3 + else), `math_change`, `console_print`, `text_join_str_num`, `logic_operation` OR of two NEQs (change detector), `variables_set/get`.

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tokytank-15-11-2022.xml` | 90 | Single version. |

## MCP relevance
Hero — demonstrates the **continuous-rotation servo "tank track"** drive train on the dotDrv shield (vs TokyRoomba which uses servos directly on OUTx with no shield), the **incremental claw** pattern with bounds + console feedback, and the **slider change-detector** gating servo writes. See DEEP.md.

## Snippet
```cpp
dotDrvStart(2);  // 7.4 V
// drive
if      (isRemoteBtnPressing(3)) { dotServoSet(0,0);   dotServoSet(1,180); }
else if (isRemoteBtnPressing(2)) { dotServoSet(0,180); dotServoSet(1,0);   }
else if (isRemoteBtnPressing(4)) { dotServoSet(0,0);   dotServoSet(1,0);   }
else if (isRemoteBtnPressing(5)) { dotServoSet(0,180); dotServoSet(1,180); }
else                              { dotServoSet(0,90);  dotServoSet(1,90); }
// claw open
if (isRemoteBtnPressing(0)) {
  dotServoSet(6, claw);
  if (claw < 140) claw += 0.1;
  consolePrint(String("claw: ") + String(claw));
}
// head only writes when slider changed
horizontal = mapFloat(getSlider(0),0,100,0,180);
vertical   = mapFloat(getSlider(1),0,100,0,180);
if (vertical != prev_vertical || horizontal != prev_horiz) GAMEPAD = true;
if (GAMEPAD) { dotServoSet(4, horizontal); dotServoSet(5, vertical); }
```
