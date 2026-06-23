# camera-cccc
**Topic:** vision-camera · **Secondary:** — · **Complexity:** intermediate · **Author(s):** Leo · **Files:** 1

## Objective
Teach the Pixy2 Color Connected Components (CCC) pipeline: train one color signature, read the largest matching block per frame, and print its attributes (x, y, width, height, signature, id, angle) to the OLED and serial console.

## Hardware required
- Pixy2 camera on the head port (I2C addr 0x54, addrLast=4)
- OLED screen for debug print
- NeoPixel strip (status LED via `setserialrgb`)

## Vision mode
Pixy CCC mode (`pixy_init` mode=0). Single trained signature: `pixy_ishasblockkind` with N5..N2=0, N1=1 (sig 1 only). Per-frame: `pixy_updateblocks` → `pixy_getblocksnum` → `pixy_getblockattr` for the largest block.

## Control loop
None — pure perception demo. No actuators are driven from the camera signal; outputs are screen text and an on-Pixy LED that reflects detection state via `pixy_setled`.

## Key blocks used
`pixy_init`, `pixy_setlamp`, `pixy_updateblocks`, `pixy_getblocksnum`, `pixy_ishasblockkind`, `pixy_getblockattr` (attrs 0,1,2,10,11,12,13), `pixy_setled`, `screen_setcursor`, `screen_fillcircle`, `print_screen`, `update_screen`, `console_print`, `setserialrgb`.

## Files in this family
| File | Author | Blocks | Notes |
|---|---|---|---|
| `xml/camerccc_4.3.xml` | Leo | 77 | Sig-1 CCC demo, attr readout to OLED |

## MCP relevance
Canonical "Pixy2 CCC starter" — shows the mandatory `pixy_init` → per-tick `pixy_updateblocks` → `pixy_getblockattr` ordering, the 5-octal signature packing in `pixy_ishasblockkind`, and the attr code map (0=sig, 1=angle, 2=id, 10=x, 11=y, 12=w, 13=h). Foundation for every pixy-CCC family below (chasing-ball, tokypixy-tankhunter).

## Snippet
```
pixy_init addrLast=4 mode=0 (CCC)        // setHeadPort(1); pixyStart(0x54, 0)
pixy_setlamp upper=0 lower=0
main_repeat:
  pixy_updateblocks
  if pixy_ishasblockkind(N5..N1 = 0,0,0,0,1):
    x   = pixy_getblockattr(1, 10)
    y   = pixy_getblockattr(1, 11)
    w   = pixy_getblockattr(1, 12)
    h   = pixy_getblockattr(1, 13)
    print "sig=", "x=", "y=", "w=", "h=", "angle=", "id="
    pixy_setled(0,255,0)
  else:
    pixy_setled(255,0,0)
  update_screen
```
