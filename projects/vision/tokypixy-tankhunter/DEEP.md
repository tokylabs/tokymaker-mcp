# tokypixy-tankhunter — Deep Dive

## 1. Overview
Ben's `TokyPixy_v5_TankHunter_20191117.xml` is the most ambitious Pixy-CCC project in the Tokymaker corpus (533 blocks). It pairs a single-signature CCC tracker with a pan/tilt gimbal and a differential tank chassis, plus a multi-state mode machine that distinguishes "target acquired" pursuit from "target lost" search. Every PID variable is shadowed by a `*_Prev` companion, which lets the file step through a clean discrete-time difference update each tick.

## 2. Vision model
- Mode: `pixy_init(addrLast=4, mode=0)` → CCC at 0x54, `setHeadPort(1)`.
- Signature: `pixy_ishasblockkind(N5..N1 = 0,0,0,0,1)` — sig 1 only.
- Per-tick: `pixy_updateblocks` then `pixy_getblockattr(index=1, attr)`:
  - attr 10 → `Pixy_X`
  - attr 11 → `Pixy_Y`
  - attr 12 → `Distance` (block width used as a monotonic distance proxy)
- Exposure: `pixy_setcamerabrightness` is called three times with a `Pixy_Brightness` variable, suggesting state-driven brightness adaptation (e.g. boosted during "search" mode).
- Lamp: `pixy_setlamp` toggled (one `upState=1`, others `upState=0`) — also state-driven.

## 3. Control architecture
The file tracks twin-axis state with explicit prev-bookkeeping:
- `Error`, `Error_Prev` — primary pan-axis error and last tick's error.
- `Pixy_X`, `Pixy_X_prev`, `Pixy_Y`, `Pixy_Y_prev` — last observed target position.
- `Pan`, `Pan_Prev`, `Pan_Target`, `Tilt`, `Tilt_Prev`, `Tilt_Target` — gimbal command pipeline (current → next → committed).
- `Distance` — width-derived range to target.
- `Motor_SpeedPercentage`, `DC_Motor_Left_State`, `DC_Motor_Right_State` — tank chassis command surface.
- Mode machine: `Pixy_State` (target acquired / lost), `HuntMode_State` (search pattern, pursuit, idle), `HuntMode_Speed`, `Display_State`.

Active gains observed as numeric literals in the file: 0.5, 0.01, 0.5, plus integer biases (60, 90, 180, 45, 30, 20, 5, 2). The PID structure is the classic
```
Pan_Target = Pan_Prev + Kp*Error + Ki*sum_Error + Kd*(Error - Error_Prev)
```
gated by `pixy_ishasblockkind`. When sig 1 is absent, `HuntMode_State` triggers a search behavior (rotation / scan) and the gimbal sweeps; on re-acquisition the PID resumes from `*_Prev` state.

Actuators: `outservo(pan)`, `outservo(tilt)` for gimbal; `output` + `outputState` (via dotDrv on OUT≥60) for the two tracks, with `logic_hl` setting direction pins. `Motor_SpeedPercentage` is the PWM magnitude; sign comes from `DC_Motor_*_State`.

## 4. Block-by-block walkthrough
1. Init: `pixy_init`, `pixy_setlamp(0,0)`, `pixy_setcamerabrightness(Pixy_Brightness)`, `dotdrv_init`.
2. Touch handler (`istouchclicked`) toggles run/idle; updates `HuntMode_State`.
3. `main_repeat`:
   - `pixy_updateblocks`.
   - `if pixy_ishasblockkind(0,0,0,0,1)`:
     - read x/y/w, store into `Pixy_X`, `Pixy_Y`, `Distance`.
     - compute `Error = Pixy_X - center`, `Error_Prev` updated at end.
     - update integrator (`math_change`), derivative (`Error - Error_Prev`).
     - compute `Pan_Target` and `Tilt_Target` using PID expressions with float gains (0.5, 0.01).
     - clamp/limit (`math_single ABS`, GT/LT checks with literal 60, 180) — `// limit` comments mark these.
     - write `outservo(pan, Pan_Target)`, `outservo(tilt, Tilt_Target)`.
     - differential tracks: derive `DC_Motor_Left_State` / `DC_Motor_Right_State` from `Pan_Target` direction and `Distance`, write `output`/`outputState`.
     - set `Pixy_State = acquired`; debug via `console_print` and `screen_println`.
   - else: `Pixy_State = lost`; `HuntMode_State` controls a scan pattern (sweep pan, rotate chassis).
4. Cleanup tail: bump `*_Prev` variables (`// set previous values`).

## 5. Hardware wiring
- Head port: Pixy (`setHeadPort(1)`) — sonar excluded.
- OUT pins ≥60 → dotDrv tank tracks; OUT <60 → pan/tilt servos.
- Touch pad on the on-board touch line for start/stop.
- OLED `screen_println` and `console_print` heavy — used as the primary debug surface (52 `console_print` blocks in the file).
- NeoPixel via `setserialrgb` for app-side status.

## 6. Patterns demonstrated
- Twin-pipeline command surface (`*`, `*_Prev`, `*_Target`) for stable PID updates.
- Block-width-as-distance proxy (attr 12).
- Mode machine layered on top of perception (acquired vs lost vs search).
- Adaptive lamp/brightness keyed off mode.
- Heavy `console_print` debugging — Ben's signature style.
- Clamp comments (`// limit`) preserved in the XML's `text` fields, a pedagogical breadcrumb.

## 7. Gotchas
- Head-port mutex with sonar — this robot cannot also use ultrasonic.
- Sig 1 must be trained on the Pixy before run.
- Distance-from-width is monotonic only for stable target orientation; a rotating ball or angled tank silhouette skews `Distance`.
- No explicit integrator wind-up clamp on `sum_Error` — long target-loss intervals can saturate it before re-acquisition.
- Search mode (`HuntMode_State`) drives motors without camera input; mind battery sag and surface friction during scan.
- 533 blocks: visual editor performance degrades noticeably. Treat as a "ceiling" example for Blockly project size.

## 8. MCP authoring guidance
- Reuse the prev/target pipeline for any tracking project — it generalizes beyond tanks.
- Add a real distance sensor: not on the head port (Pixy owns it); use an alternative analog distance input and replace the `Distance` derivation.
- Strip the search/hunt mode for a simpler tracker; the perception + PID core is portable.
- Lower complexity: collapse twin-PID into single-axis (pan only) and remove the chassis to get a pan-only camera tracker.

## 9. Variants table
Single file (v5). The "20191117" date and `v5` version_note imply earlier iterations exist outside this corpus.

## 10. Representative XML snippet
```xml
<block type="pixy_init"><field name="addrLast">4</field><field name="mode">0</field>
<block type="main_repeat">
  <block type="pixy_updateblocks">
  <block type="controls_if">
    <block type="pixy_ishasblockkind"><field name="N1">1</field>...
    <block type="variables_set"><field name="VAR">Pixy_X</field>
      <block type="pixy_getblockattr"><field name="attr">10</field>
    <block type="variables_set"><field name="VAR">Distance</field>
      <block type="pixy_getblockattr"><field name="attr">12</field>
    <block type="variables_set"><field name="VAR">Pan_Target</field>
      <!-- Pan_Prev + 0.5*Error + 0.01*sum + Kd*(Error-Error_Prev) -->
  <block type="text"><field name="TEXT">// limit</field>
  <block type="text"><field name="TEXT">// set previous values</field>
```
