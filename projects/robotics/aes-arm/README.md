# aes-arm
**Topic:** robotics-arm · **Secondary:** vision-camera, iot, ar · **Complexity:** advanced · **Author(s):** AES arm · **Files:** 10

## Objective
Ten heterogeneous projects all built around the AES (Anthropic Education School / classroom) servo-arm chassis. Despite the family name, the files are essentially ten distinct robotics projects sharing one hardware base: a 5-DOF arm whose servos sit on OUT1..OUT5. Variants include arm calibration, position recording/playback, Pixy2 color sorting, an IoT greenhouse, an AR-rendered greenhouse dashboard, a Namaste door (gesture + ultrasonic), and a "surgeon bot" demo.

## Hardware required
- Tokymaker board (5 OUTx, OLED, buttons, touchpads)
- 5 hobby servos (base, shoulder, elbow, wrist, gripper) on OUT1..OUT5
- 4 analog pots on IN1..IN4 (34/33/32/39) for teleop / calibration
- Project-specific extras:
  - Pixy2 camera (sorting variants)
  - Ultrasonic sensor (Namaste door)
  - NeoPixel strip (door lights, greenhouse mood)
  - Soil / DHT-style sensors on inputs (greenhouse)
  - WiFi + Adafruit IO MQTT (greenhouse), AR runtime (`green_house_iot_ar`)

## Mechanical config
- The arm is wired **direct (no dotDrv shield)** in 8 of 10 files.
- Servo→pin mapping (consistent across files): **base=OUT1=23, shoulder=OUT2=26, elbow=OUT3=25, wrist=OUT4=5, gripper=OUT5=27**.
- Pots: IN1=34, IN2=33, IN3=32, IN4=39 (gripper).
- Only `green-house-_-iot.xml` declares `dotdrv_init` and uses motor-shield pins (60, 62, 65) — it's a different physical rig (greenhouse, not the arm).
- `green_house_iot_ar.xml` is an AR-runtime-only file (browser JS target), no Arduino hardware blocks.
- `disable_upload` appears in several files — locks the board so it only accepts new uploads while holding button B (classroom safety).

## Key blocks used
`outservo`, `read_input`, `math_mapinput`, `math_map`, `static_array_set/get` (implicit in calibration), `istouchclicked`, `isbuttonpressing`, `pixy_init`, `pixy_updateblocks`, `pixy_ishasblockkind`, `pixy_setlamp`, `pixy_setcamerabrightness`, `setserialrgb`, `ultrasonic_read`, `screen_*`, `playtone`/`muteout`, `wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iot_isconnected`, `ar_*` (AR variant), `disable_upload`, `text_join_str_num`, `controls_if`, `repeat_until`, `timer_every`.

## Files in this family

| File | Blocks | Hardware role | Variant |
|---|---|---|---|
| `arm-ball-automatic-robot.xml` | 183 | 5-DOF arm + multiple sensors | Auto pick-and-place ball routine |
| `green-house-_-iot.xml` | 178 | greenhouse rig (servo+motor shield+IoT) | WiFi + Adafruit IO + NeoPixel mood + servo vent |
| `ottoky-namaste-door.xml` | 97 | servo door + ultrasonic + buzzer + matrix face | Greets/opens on proximity |
| `positions.xml` | 91 | 5-DOF arm + pots + buttons | Position recorder / replayer |
| `camera-cap-sorting-yellow.xml` | 88 | 1-DOF chute + Pixy + NeoPixel | Single-color (yellow) bottle-cap sorter |
| `aes-camera-sorting.xml` | 77 | 1-DOF chute + Pixy + NeoPixel | Multi-color cap sorter |
| `calibration.xml` | 55 | 5-DOF arm + 4 pots | Calibration / trim tool |
| `surgeon-bot.xml` | 27 | 5-DOF arm + 4 pots | Pure live teleop demo |
| `green_house_iot_ar.xml` | 19 | AR runtime only (browser) | 3D scene tied to Adafruit IO feeds |
| `door-lights.xml` | 12 | NeoPixel + light sensor | Auto-on courtesy lights |

## MCP relevance
Demonstrates many distinct robotics archetypes from a single hardware base:
- Pure teleop (`surgeon-bot`)
- Calibration utilities (`calibration`)
- Position teach-and-replay (`positions`)
- Vision-driven sorting (`aes-camera-sorting`, `camera-cap-sorting-yellow`)
- Sensor-triggered actuation (`ottoky-namaste-door`)
- IoT-monitored ambient system (`green-house-_-iot`)
- AR data visualization (`green_house_iot_ar`)
- Pure NeoPixel reactive lighting (`door-lights`)
- Composite auto-routine (`arm-ball-automatic-robot`)

This makes aes-arm the family to point the MCP at when the user describes a project as "an arm that does X" — there is almost certainly a near-match here.

See `DEEP.md` for a per-file breakdown.
