# camera-line-leo
**Topic:** vision-camera · **Secondary:** robotics-wheels · **Complexity:** intermediate · **Author(s):** Leo · **Files:** 1

## Objective
Demonstrate Pixy2 line-tracking pipeline: detect the main line vector, detect intersections and barcodes, and surface all features to the OLED. Counterpart to `camera-cccc` but for the line-tracking firmware mode.

## Hardware required
- Pixy2 on head port (I2C 0x54, addrLast=4), line-tracking firmware mode
- OLED screen
- NeoPixel (status)
- No motors in this demo — perception only

## Vision mode
Pixy line-tracking (`pixy_init` mode=1). Per tick: `pixy_updatelinemainfeatures` then queries `pixy_islinevector`, `pixy_islineintersection`, `pixy_islinebarcode`. Vector attrs read via `pixy_getlinevectorattr` (attrs 0, 10, 11, 12, 13 — x0, y0, x1, y1, index).

## Control loop
None in this file. `pixy_setdefaultturn(0)` (go straight at unseen intersection) and `pixy_setnextturn(90)` (next intersection: left) are configured to show how steering hints are wired, but no motor blocks consume the data.

## Key blocks used
`pixy_init`, `pixy_setlamp`, `pixy_updatelinemainfeatures`, `pixy_islinevector`, `pixy_islineintersection`, `pixy_islinebarcode`, `pixy_getlinevectorattr`, `pixy_getlinebarcode`, `pixy_setdefaultturn`, `pixy_setnextturn`, `pixy_setled`, `screen_drawline`, `print_screen`, `update_screen`, `setserialrgb`.

## Files in this family
| File | Author | Blocks | Notes |
|---|---|---|---|
| `xml/camerline_4.3.xml` | Leo | 68 | Line-vector + intersection + barcode readout |

## MCP relevance
The reference for Pixy line-tracking on Tokymaker. Pairs with `camera-cccc` so that the two together cover both Pixy modes the platform supports. Downstream consumers: `linefollower` (camera variants) and `self-driving-porche` extend this template with motor blocks and intersection logic.

## Snippet
```
pixy_init addrLast=4 mode=1 (line)        // setHeadPort(1)
pixy_setdefaultturn 0      // straight at unannounced intersections
pixy_setnextturn 90        // left at the next intersection
pixy_setlamp upper=1
main_repeat:
  pixy_updatelinemainfeatures
  if pixy_islinevector:
    x0 = pixy_getlinevectorattr(10); y0 = (11); x1 = (12); y1 = (13)
    screen_drawline(x0,y0,x1,y1)
  if pixy_islineintersection: print "Intersection"
  if pixy_islinebarcode == 6: ... ; if == 5: ...
  update_screen
```
