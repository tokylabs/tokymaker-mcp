# ottoky-walker
**Topic:** robotics-walker · **Secondary:** audio-music · **Complexity:** complex · **Author(s):** Ben, granada, ottoky wheels, root, tracy · **Files:** 20

## Objective
Otto-style bipedal/wheeled Ottoky robot programs: hand-coded servo gait sequences, motor-shield drive trains, OLED face animations, gamepad/touch teleop, IoT pomodoro, Pixy2 vision, and emotional matrix-LED faces. Spans the full Ottoky ecosystem from 10-block beginner sketches to 1870-block hero programs.

## Hardware required
- Tokymaker board (5 OUTx, screen, touchpads, head NeoPixel)
- 4 servos for the biped (left/right hip + foot) OR 2-4 motors on dotDrv shield for the wheeled variants
- Optional: dotDrv motor shield on OUT5 (M1-M4 + S1-S8)
- Optional: ultrasonic on sonar port, Pixy2 camera, WiFi/MQTT (one file)
- Optional: NeoPixel strip for mood LEDs

## Mechanical config
Two electrical topologies appear:
- **Direct servo**, no shield: OUT1=23, OUT2=26, OUT3=25, OUT4=5, OUT5=27 — used by `tokyotto3`, `tokyotto_walk`, `ottoky_v4`, `ottoky.xml`, `robot-ottoky-car-granadabot`, `ottoky-lite`, `ottoky-2eyes`, `ottoky-eye`, `otto_v2`.
- **dotDrv motor shield on OUT5**: M1..M4 (60..63) for wheels, S1..S4 (60..63) for biped servos — used by `ottoky-simple`, `ottoky-wheels*`, `ottoky-arm-motorshield-1`, `ottoky-ben*`, `ottoky-control`, `ottoky_emotions_motorshield_6`, `ottoky-wheels-pomodoro-+-gamepad-+-arm`.
- Only `ottoky-ben-modified` uses the canonical `ottoky_init`/`ottoky_move` block pair; every other walker hand-codes the gait via `outservo` + `delayms` + `controls_repeat_ext`.

## Key blocks used
`outservo`, `dotdrv_init`, `ottoky_init`, `ottoky_move`, `read_input`, `math_map`, `math_mapinput`, `delayms`, `controls_repeat_ext`, `screen_*` (face + matrix), `screen_paint_image`, `screen_draw_matrix8`, `istouchclicked`, `isGamepadButtonPressing`, `GamepadSliderInput`, `pixy_init`/`pixy_updateblocks`/`pixy_ishasblockkind`, `iotplatform_*`, `setserialrgb`, `playnote`/`playtone`, `timer_every`.

## Files in this family

| File | Author | Blocks | Topology | Notable variant |
|---|---|---|---|---|
| `otto_v2.xml` | tracy | 1870 | direct servo + Pixy | Pixy2 CCC tracking + OLED eyes, largest program |
| `ottoky-ben-modified.xml` | granada | 932 | direct OUTx + dotDrv + ottoky_init | Only file using canonical `ottoky_init`/`ottoky_move` |
| `ottoky_ben_2021112_edited20231108.xml` | Ben | 927 | direct OUTx + dotDrv | Ben's hand-coded gait + OLED face |
| `ottoky-ben.xml` | granada | 927 | direct OUTx + dotDrv | Sibling of `ottoky-ben-modified` (no `ottoky_init`) |
| `ottoky-wheels-pomodoro-+-gamepad-+-arm.xml` | ottoky wheels | 683 | dotDrv (M+S) | Pomodoro + gamepad + MQTT + NeoPixel + arm |
| `ottoky-simple.xml` | root | 558 | dotDrv S1-S4 | Hand-coded gait, 8x8 matrix face, timers |
| `ottoky_emotions_motorshield_6.xml` | root | 414 | dotDrv | Matrix-LED emotional face + biped gait |
| `ottoky_v4.xml` | root | 244 | direct servo | Older gait + tones, no ultrasonic |
| `ottoky-wheels-3.xml` | ottoky wheels | 224 | dotDrv | Wheeled, NeoPixel, touchpad pomodoro |
| `tokyotto_walk.xml` | root | 207 | direct servo | Pure gait loop with tones |
| `ottoky.xml` | root | 193 | direct servo | Mid-era walk + buzzer |
| `tokyotto3.xml` | root | 157 | direct servo | Adds `ultrasonic_read` for obstacle stop |
| `ottoky-wheels-simple-2.xml` | ottoky wheels | 85 | dotDrv | Touch teleop wheels |
| `ottoky-2eyes.xml` | root | 79 | screen only | OLED eyes animation |
| `ottoky-eye.xml` | root | 67 | screen only | OLED single-eye animation |
| `robot-ottoky-car-granadabot.xml` | granada | 55 | direct + matrix | Granada classroom variant |
| `ottoky-arm-motorshield-1.xml` | root | 34 | dotDrv S1-S4 | Arm servo demo, slider-driven |
| `ottoky-control.xml` | root | 32 | dotDrv | Minimal remote-control test |
| `ottoky-wheels-simple.xml` | ottoky wheels | 31 | dotDrv | Bare wheels touch test |
| `ottoky-lite.xml` | root | 10 | direct OUT4/OUT5 | Lightest 2-servo follower |

## MCP relevance
Teaches the two canonical ways to drive an Ottoky: the high-level `ottoky_init`/`ottoky_move` API vs hand-coded `outservo` sequences. Demonstrates dotDrv wiring conventions (OUT5 port, M=60..63, S=60..67), OLED face composition (`screen_paint_image`, `screen_drawcircle`, `screen_draw_matrix8`), and sensor-driven behaviors (ultrasonic obstacle stop, Pixy2 enemy tracking, touch/gamepad teleop). The pomodoro+arm file demonstrates cross-domain composition (timer + IoT + NeoPixel + servo) in a single program.

See `DEEP.md` for the full block-by-block treatment.
