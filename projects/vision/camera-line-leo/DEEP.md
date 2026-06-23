# camera-line-leo — Deep Dive

## 1. Overview
Leo's `CamerLine_4.3.xml` is the canonical Pixy2 line-tracking reader. Where `camera-cccc` exercises the CCC pipeline, this file exercises the line pipeline: the main line vector, intersection detection, and on-track barcodes. There is no actuator; the program draws the detected vector on the OLED and prints intersection / barcode events.

## 2. Vision model
- Mode: `pixy_init` with `mode=1` → line-tracking. Generator emits `setHeadPort(1); pixyStart(0x54, 1)`.
- Address: addrLast=4 → 0x54.
- Cadence: one `pixy_updatelinemainfeatures` per `main_repeat` tick. All subsequent `pixy_getlinevectorattr` / `pixy_getlinebarcode` / `pixy_getintersectionline*` calls in that tick read from the refreshed snapshot.
- Vector attr codes used: 10, 11, 12, 13, 0 — these correspond to the firmware's `pixyGetLineVectorAttr(1, attr)` mapping (vector endpoints x0/y0/x1/y1, plus index). The `1` argument is the line index (main line).
- Steering hints: `pixy_setdefaultturn(0)` and `pixy_setnextturn(90)` — angles in degrees, 0 = straight, 90 = left, -90 = right per the dictionary.

## 3. Control architecture
No control loop in this file. However, the steering-hint blocks (`setdefaultturn` / `setnextturn`) preview the control surface that downstream families use: the Pixy itself biases the chosen vector at intersections according to these hints, so downstream control law only needs to track the vector's x-error and let the camera decide intersection paths.

## 4. Block-by-block walkthrough
1. `pixy_init(addrLast=4, mode=1)` — line firmware mode.
2. `pixy_setdefaultturn(0)` and `pixy_setnextturn(90)` — steering hints registered with the camera.
3. `pixy_setlamp(upper=1)` — top lamp on for line contrast.
4. `main_repeat`:
   - `pixy_updatelinemainfeatures` — mandatory refresh.
   - `if pixy_islinevector`: read endpoints via `pixy_getlinevectorattr(attr)` and `screen_drawline(x0,y0,x1,y1)`.
   - `if pixy_islineintersection`: OLED label "Intersection".
   - `pixy_getlinebarcode` compared against literals (e.g. 6, 5) to trigger labels.
   - `pixy_setled` for camera-side feedback; `setserialrgb` for app-side feedback.
   - `update_screen` flushes once per tick.

## 5. Hardware wiring
- Head port owned by Pixy (`setHeadPort(1)`) — incompatible with sonar.
- No motor outputs configured.
- OLED at 0x3D.
- Pixy upper lamp on; lower lamp off.

## 6. Patterns demonstrated
- The line-mode "update once → query many" cadence (mirrors CCC's pattern with `pixy_updateblocks`).
- Drawing the live line vector to the OLED is a powerful debug trick — shows whether perception or control is at fault.
- Pre-configured turn hints communicate desired path through intersections without imperative branching.
- Barcode-driven event logic (literal compare on `pixy_getlinebarcode` value 0..15).

## 7. Gotchas
- Mode-1 firmware is a separate Pixy firmware flavor from CCC; the wand-trained color sigs do not apply to line mode.
- Without `pixy_updatelinemainfeatures` in the same tick, line queries return stale or zero data.
- Head-port mutex: cannot coexist with sonar.
- Lamp settings matter — line detection collapses on glossy or low-contrast surfaces.
- `pixy_setdefaultturn` / `pixy_setnextturn` accept signed degrees; the value is consumed by the Pixy, not interpolated in Tokymaker firmware.

## 8. MCP authoring guidance
- To turn this into a line-follower: compute `error = ((x0 + x1)/2) - frame_center` and feed `error * Kp` into differential motor outputs. See `linefollower/linefollower.xml` for the worked example.
- To respond to barcodes: replace OLED labels with `pixy_setnextturn(±90 or 0)` based on the barcode value — this is exactly what `self-driving-porche` does.
- To swap to CCC mode: change `pixy_init mode` to 0 and use the `pixy_updateblocks` / `pixy_getblockattr` pair instead.

## 9. Variants table
Single file in this family. The "experimental trajectory" lives downstream: `linefollower` and `self-driving-porche` adopt this template and bolt motors + intersection routing on top.

## 10. Representative XML snippet
```xml
<block type="pixy_init"><field name="addrLast">4</field><field name="mode">1</field>
<block type="pixy_setdefaultturn"><field name="angle">0</field>
<block type="pixy_setnextturn"><field name="angle">90</field>
<block type="main_repeat">
  <block type="pixy_updatelinemainfeatures">
  <block type="controls_if">
    <block type="pixy_islinevector">
    <block type="screen_drawline">
      <block type="pixy_getlinevectorattr"><field name="attr">10</field>...
```
