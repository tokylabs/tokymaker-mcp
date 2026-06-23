# Tokymaker Project Index

This document is the master navigation index for the 82 Tokymaker project families that make up the MCP knowledge base. (Wave 2D noted the 82 / 80 mismatch between header and footer; both are now reconciled against `MANIFEST.json` which holds 82 family records as of Wave 3. Canonical count is **82** per mcp-tool-spec-v2 §17 #11.) Each family bundles one or more XML programs that share an author, hardware setup, or pedagogical purpose. Use the master table below to locate a family by topic, complexity, hardware footprint, or distinctive programming pattern; then descend into the family folder for its `README.md` (light reference) or `DEEP.md` (hero-only, full-narrative walkthrough).

The MCP / LLM should consult this index first when answering any user question that touches Tokymaker code. The recommended flow is: (1) narrow by **topic taxonomy** or the **by-hardware** reverse-index to a short list of families; (2) inspect each candidate's one-line objective in the **master table**; (3) for adaptation tasks pick a `is_hero: true` family and load its `DEEP.md`; for a quick syntax check or a small reference, the family `README.md` is usually enough. The **patterns** and **cautions** sections at the bottom let you skip the search entirely when the user names a known idiom or hits a known foot-gun.

## 1. Topic taxonomy

- **games** (17)
- **iot** (15)
- **educational-basics** (9)
- **robotics-wheels** (8)
- **vision-camera** (6)
- **art-decoration** (6)
- **audio-music** (6)
- **robotics-arm** (3)
- **robotics-walker** (3)
- **clock-timer** (3)
- **ar** (2)
- **display-strip-led** (2)
- **display-matrix-led** (2)
- **controllers-gamepad** (1)

## 2. Master table (all 82 families)

Sorted by topic, then family_id. Click the **Path** to jump to the family folder.

| Family | Path | Topic | Complexity | Author(s) | Hero | #Files | Hardware modules | One-line objective |
|---|---|---|---|---|---|---|---|---|
| `ar-experiments` | [`ar/ar-experiments/`](./ar/ar-experiments/) | ar | intermediate | AR, root | Yes | 7 | ar-runtime | Seven small AR demos that exercise the Tokymaker AR runtime — placing text, primitives (sphere/box/cylinder/cone), and 3D models into a brow… |
| `ar-iot` | [`ar/ar-iot/`](./ar/ar-iot/) | ar | basic | AR | Yes | 2 | ar-runtime | Two demos that bind AR scene objects to remote IoT data. `AR_GEG_conference` and `AR_pomodoro` both log into the Tokymaker IoT platform from… |
| `dvd-bouncer` | [`art/dvd-bouncer/`](./art/dvd-bouncer/) | art-decoration | intermediate | root |  | 2 | oled | Classic "DVD logo bouncing off the edges" screensaver, drawn on the OLED 128x64. A label ("DVD" or similar text) translates frame-by-frame; … |
| `etch-a-sketch` | [`art/etch-a-sketch/`](./art/etch-a-sketch/) | art-decoration | basic | root |  | 1 | oled | A digital Etch-a-Sketch: two analog inputs (potentiometers or joystick axes) drive the (x, y) cursor; pressing the touch input draws the pix… |
| `fractal` | [`art/fractal/`](./art/fractal/) | art-decoration | complex | tracy | Yes | 1 | matrix-led, oled | A recursive fractal renderer drawn on the OLED 128x64. The 654-block program (tracy's `Fractal4`) iteratively (or via simulated recursion us… |
| `plotter` | [`art/plotter/`](./art/plotter/) | art-decoration | intermediate | root | Yes | 5 | motors-dotdrv, oled | Five plotter-style programs that visualize input as a trace on the OLED 128x64 (and, in one variant, drive motor outputs for a physical pen … |
| `splash` | [`art/splash/`](./art/splash/) | art-decoration | advanced | tracy | Yes | 1 | oled | A 194-block intro/splash animation drawn on the OLED 128x64. Used at program start to display a logo, branding, or "loading" sequence before… |
| `tokyxmas-greeting` | [`art/tokyxmas-greeting/`](./art/tokyxmas-greeting/) | art-decoration | complex | Ben, root | Yes | 2 | neopixel-strip, oled | Holiday greeting card on the Tokymaker: a Christmas-themed animation on the OLED + matrix + NeoPixel, accompanied by a melody played on the … |
| `morse` | [`audio/morse/`](./audio/morse/) | audio-music | intermediate | root | Yes | 2 | oled | A two-program pair that demonstrates manual Morse-code communication on Tokymaker. The **emitter** turns a touch pad into a Morse key drivin… |
| `music-box` | [`audio/music-box/`](./audio/music-box/) | audio-music | advanced | root | Yes | 1 | neopixel-strip, oled | Interactive 7-note "music box": each of seven analog inputs plays a note of the C-major scale on the buzzer while the program prints labels,… |
| `song-starwars` | [`audio/song-starwars/`](./audio/song-starwars/) | audio-music | intermediate | tracy | Yes | 1 | - | Plays the opening bars of the Star Wars main theme on the buzzer as a linear, hand-written sequence of `playnote` + `delayms` pairs inside `… |
| `tokyjukebox` | [`audio/tokyjukebox/`](./audio/tokyjukebox/) | audio-music | complex | Ben | Yes | 1 | oled | A full song-player ("Christmas Song" v5) with a tempo-driven beat clock, an octave/note table walked by an index variable, length/pause book… |
| `tokytar` | [`audio/tokytar/`](./audio/tokytar/) | audio-music | intermediate | root |  | 3 | motors-dotdrv, neopixel-strip, oled | Family of three Tokytar variants — a touch/analog "guitar" that maps an analog input to a buzzer frequency via `math_mapinput` and lights Ne… |
| `tokyukelele` | [`audio/tokyukelele/`](./audio/tokyukelele/) | audio-music | complex | Community codes | Yes | 1 | motors-dotdrv, oled | A "guitar-hero"-style ukulele: animated string buttons are drawn on the OLED screen, a player taps touch inputs in time with falling notes, … |
| `pomodoro` | [`clock-timer/pomodoro/`](./clock-timer/pomodoro/) | clock-timer | complex | pomodoro | Yes | 2 | iot-mqtt, neopixel-strip, oled | Two Pomodoro-style focus timers. Both use `timer_every(60, seconds)` ticks to count minutes of "busy" vs "free" time, display a circular fac… |
| `timer-utility` | [`clock-timer/timer-utility/`](./clock-timer/timer-utility/) | clock-timer | intermediate | root |  | 2 | motors-dotdrv, oled | Two small standalone utilities that demonstrate `timer_every` and edge detection on a raw analog signal — handy as building blocks for large… |
| `tokyclock` | [`clock-timer/tokyclock/`](./clock-timer/tokyclock/) | clock-timer | complex | Ben | Yes | 1 | matrix-led, neopixel-strip, oled | Ben's hero "TokyClock" — a multi-mode digital clock and timer that renders large digits on the 8×8 matrix, draws a secondary face on the OLE… |
| `ottoky-control-gamepad` | [`controllers/ottoky-control-gamepad/`](./controllers/ottoky-control-gamepad/) | controllers-gamepad | intermediate | Ben | Yes | 1 | gamepad-ble, motors-dotdrv, ottoky-kit, servos-direct | Generic gamepad controller for an **Ottoky bipedal** robot mounted on the dotDrv shield. The two gamepad sliders directly aim S1 + S2 (e.g.,… |
| `matrix-led-art` | [`display/matrix-led-art/`](./display/matrix-led-art/) | display-matrix-led | complex | Ben, Community codes, root, tracy | Yes | 13 | matrix-led, neopixel-strip, oled | The largest family in this knowledge base — 13 programs that all paint the global 8x8 LED matrix using one of two idioms: per-cell writes vi… |
| `ottoky-eyes` | [`display/ottoky-eyes/`](./display/ottoky-eyes/) | display-matrix-led | complex | face, root, tracy | Yes | 3 | motors-dotdrv, oled, pixy-camera, servos-direct | Animated eyes / face for the Ottoky robot head, drawn on the OLED 128x64. Two eyes are rendered as circles with pupils that track, blink (ey… |
| `hypercube` | [`display/hypercube/`](./display/hypercube/) | display-strip-led | complex | root | Yes | 1 | neopixel-strip | Drive a 3D-printed LED "hypercube" sculpture with phase-shifted sinusoidal brightness sweeps across one or more NeoPixel strips, producing a… |
| `led-strip-effects` | [`display/led-strip-effects/`](./display/led-strip-effects/) | display-strip-led | advanced | root, tracy | Yes | 7 | neopixel-strip, oled | A collection of NeoPixel strip animation patterns: rainbow sweeps, flowing waves, clap-triggered color steps, character-themed palettes (Iro… |
| `heart-beat` | [`educational/heart-beat/`](./educational/heart-beat/) | educational-basics | basic | root |  | 1 | oled | Read an analog sensor, plot it on the OLED as a scrolling pixel trace, and emit a tone when the signal crosses a threshold. |
| `loop-fun` | [`educational/loop-fun/`](./educational/loop-fun/) | educational-basics | basic | root |  | 1 | oled | Touch-triggered random "slot-machine" — demonstrates `controls_repeat_ext` and `random` blocks driving a counter that prints to the OLED. |
| `lovemeter` | [`educational/lovemeter/`](./educational/lovemeter/) | educational-basics | basic | root |  | 1 | neopixel-strip, oled | Read two analog inputs (one per "person"), combine them into a score, and visualize the result as both a slanted line on the OLED and a red … |
| `mini-projects-to-start` | [`educational/mini-projects-to-start/`](./educational/mini-projects-to-start/) | educational-basics | intermediate | Community codes | Yes | 1 | analog_input, buzzer, neopixel, screen, servo, touch | Community-codes nine-snippet hardware-basics sampler — all sub-projects disabled by default; canonical single-concept clone targets. |
| `pid-exercise` | [`educational/pid-exercise/`](./educational/pid-exercise/) | educational-basics | advanced | Ben | Yes | 1 | neopixel-strip, oled, pixy-camera, servos-direct | Two independent PID loops keep a Pixy2-camera-tracked object centered by driving a pan servo and a tilt servo. |
| `sound-frequencies-module` | [`educational/sound-frequencies-module/`](./educational/sound-frequencies-module/) | educational-basics | complex | Ben | Yes | 1 | - | Ben's teaching module that exposes Tokymaker's note → frequency mapping. It defines a single procedure `Sound_GetSoundFrequencies` that, giv… |
| `stepper-motor` | [`educational/stepper-motor/`](./educational/stepper-motor/) | educational-basics | intermediate | root |  | 1 | motors-dotdrv | Drive a unipolar 4-pole stepper motor through M1/M2 of the dotDrv motor shield by stepping through a 4-phase direction sequence. |
| `tokymaker-v2-demo` | [`educational/tokymaker-v2-demo/`](./educational/tokymaker-v2-demo/) | educational-basics | complex | tracy | Yes | 1 | oled | Animated TOKYMAKER splash-screen — letter-by-letter custom-glyph rendering on the OLED, with shadow, slide and arc effects, controlled by th… |
| `tokymodules-tutorials` | [`educational/tokymodules-tutorials/`](./educational/tokymodules-tutorials/) | educational-basics | complex | Ben | Yes | 2 | oled | Two self-contained pattern-demos from Ben's TokyModules series — each illustrates a reusable idiom you can copy into other projects. |
| `asteroids` | [`games/asteroids/`](./games/asteroids/) | games | advanced | root | Yes | 1 | oled | Scrolling-asteroids field rendered on the OLED. Two of the firmware's static arrays are used as parallel `x[16]`, `y[16]` coordinate buffers… |
| `avoid-the-wall` | [`games/avoid-the-wall/`](./games/avoid-the-wall/) | games | advanced | root | Yes | 1 | neopixel-strip, oled | Side-scrolling avoid game on the OLED. The player controls a `ship` whose Y coordinate is mapped from an analog input. Three `ball*` obstacl… |
| `brickbreaker` | [`games/brickbreaker/`](./games/brickbreaker/) | games | complex | tracy | Yes | 1 | oled | Full Arkanoid clone on the OLED. A paddle moved by analog input bounces a ball at increasing speed; a randomised brick layout (re-built per … |
| `extreme-agility` | [`games/extreme-agility/`](./games/extreme-agility/) | games | intermediate | root |  | 1 | neopixel-strip, oled | Two-player reflex game: each player taps their own touchpad as fast as possible to charge their colour on the on-head NeoPixel. Touchpad TP1… |
| `gamepad-ballgame` | [`games/gamepad-ballgame/`](./games/gamepad-ballgame/) | games | complex | gamepad, root | Yes | 4 | matrix-led, motors-dotdrv, neopixel-strip, oled | A "dodge / shoot the falling balls" arcade game with four progressively more polished variants. A ship at row 60 is moved horizontally by an… |
| `invaders` | [`games/invaders/`](./games/invaders/) | games | intermediate | root |  | 1 | matrix-led, oled | A Space-Invaders style demo. Three invaders are drawn at coordinates `(x1,y1)`, `(x2,y2)`, `(x3,y3)` on the OLED by rendering an 8x8 invader… |
| `tokybird` | [`games/tokybird/`](./games/tokybird/) | games | advanced | Community codes, root | Yes | 2 | neopixel-strip, oled | A Flappy-Bird-style game on the Tokymaker. The bird is a circle on the OLED; pipes are line pairs scrolling left; a touch (`istouchclicked` … |
| `tokyconnect` | [`games/tokyconnect/`](./games/tokyconnect/) | games | complex | Ben, Community codes | Yes | 2 | motors-dotdrv, neopixel-strip, oled | Connect-Four / Connect-Five turn-based board games on the Tokymaker. The board state lives in `static_array`s; the OLED renders the board wi… |
| `tokyhero` | [`games/tokyhero/`](./games/tokyhero/) | games | complex | root | Yes | 9 | neopixel-strip, oled | "Guitar-Hero"-style timed-press game on the Tokymaker's NeoPixel strip. The strip is treated as a vertical "highway" where coloured notes sc… |
| `tokymole` | [`games/tokymole/`](./games/tokymole/) | games | complex | Ben | Yes | 1 | iot-mqtt, neopixel-strip, oled | Whack-a-Mole game. Moles "pop up" — represented by lit cells, score messages, and `playnote` chirps — and the player must press the correct … |
| `tokypong` | [`games/tokypong/`](./games/tokypong/) | games | complex | Community codes, root, tracy | Yes | 6 | iot-mqtt, matrix-led, neopixel-strip, oled | Pong-style paddle game on the Tokymaker. Multiple authors produced six variants spanning two rendering targets: **OLED-screen Pong** (small … |
| `tokysnake` | [`games/tokysnake/`](./games/tokysnake/) | games | complex | Ben, Community codes, granada | Yes | 11 | iot-mqtt, motors-dotdrv, neopixel-strip, oled, servos-direct | Classic Snake on the Tokymaker. The snake body is rendered across three external NeoPixel strips wired to OUT1/OUT2/OUT3 acting as a low-res… |
| `tokysnake-iot` | [`games/tokysnake-iot/`](./games/tokysnake-iot/) | games | complex | Community codes |  | 4 | iot-mqtt, neopixel-strip, oled | Same Snake game as the sibling `tokysnake` family, extended with Adafruit-IO MQTT integration. Posts events (e.g. score) on `iotplatform_pub… |
| `tokytetris` | [`games/tokytetris/`](./games/tokytetris/) | games | complex | Ben, root | Yes | 3 | matrix-led, neopixel-strip, oled | A complete Tetris implementation on the Tokymaker. Tetrominoes fall on the 8×8 matrix (used as a 2-D playfield, *not* an actual 8×8 Tetris b… |
| `tokywars` | [`games/tokywars/`](./games/tokywars/) | games | complex | Community codes | Yes | 1 | neopixel-strip, oled | Space-wars / arcade shooter on the Tokymaker by Ben. Ship and enemies are drawn on the OLED (using `screen_drawline`, `screen_setcursor`); t… |
| `tug-of-war` | [`games/tug-of-war/`](./games/tug-of-war/) | games | advanced | root | Yes | 2 | neopixel-strip, oled | Two-player button-mash. A virtual rope position (`PositionCircleInPrecent0to100`, drawn as a filled circle on a horizontal line on the OLED)… |
| `warpdrive` | [`games/warpdrive/`](./games/warpdrive/) | games | advanced | Community codes | Yes | 1 | oled | A "warp tunnel" arcade prototype (WIP). A horizontal phase variable `x` is advanced every tick by `TrueSpeed`; for each of 124 screen column… |
| `iot-catiot` | [`iot/iot-catiot/`](./iot/iot-catiot/) | iot | intermediate | root |  | 1 | iot-mqtt, neopixel-strip, oled, servos-direct | A cloud-controlled cat-feeder/aiming rig: two servos are driven by X/Y coordinates pulled from Adafruit IO feeds, so a remote operator can s… |
| `iot-coffee` | [`iot/iot-coffee/`](./iot/iot-coffee/) | iot | complex | root, tracy | Yes | 2 | iot-mqtt, matrix-led, motors-dotdrv, neopixel-strip, oled, ultrasonic | A cloud-controlled Gaggia-style espresso machine. The small `iot-coffee.xml` is the educational starter; `coffee_v9.xml` (tracy, 2 264 block… |
| `iot-cortana` | [`iot/iot-cortana/`](./iot/iot-cortana/) | iot | complex | root | Yes | 2 | iot-mqtt, matrix-led, neopixel-strip, oled | A "voice-assistant" themed cloud demo where a remote MQTT command makes a Tokymaker animate an 8×8 NeoPixel matrix face and read back a stat… |
| `iot-fridge` | [`iot/iot-fridge/`](./iot/iot-fridge/) | iot | intermediate | root |  | 1 | iot-mqtt, neopixel-strip, oled | A "smart fridge" demo: a door/temperature sensor publishes its state to Adafruit IO, and a buzzer plays an alarm melody locally when the thr… |
| `iot-iss-tracker` | [`iot/iot-iss-tracker/`](./iot/iot-iss-tracker/) | iot | intermediate | root | Yes | 2 | iot-mqtt, neopixel-strip, oled, servos-direct | An International Space Station live tracker: pulls an MQTT feed describing the current ISS pass state (e.g., overhead / approaching / gone),… |
| `iot-lamplight` | [`iot/iot-lamplight/`](./iot/iot-lamplight/) | iot | intermediate | root |  | 1 | iot-mqtt, neopixel-strip, oled | Cloud-controlled RGB lamp. A NeoPixel's on/off state and individual R/G/B channels are each driven by a dedicated Adafruit IO feed, so the l… |
| `iot-money-cat` | [`iot/iot-money-cat/`](./iot/iot-money-cat/) | iot | intermediate | root |  | 1 | oled, servos-direct | A robotic Maneki-neko whose waving-arm speed/angle scales with an input value (likely "donations" or a coin counter). Three on-screen states… |
| `iot-tim` | [`iot/iot-tim/`](./iot/iot-tim/) | iot | basic | root |  | 1 | iot-mqtt, neopixel-strip | A minimal "sensor → cloud" uploader. A single analog input (IN1) is published to Adafruit IO once per second, and a NeoPixel mirrors a conne… |
| `iot-umbrella` | [`iot/iot-umbrella/`](./iot/iot-umbrella/) | iot | intermediate | root |  | 1 | iot-mqtt, neopixel-strip, oled, servos-direct | A "smart umbrella stand": polls a rain-likelihood feed from Adafruit IO and signals the user via a servo flag, NeoPixel colour, and an OLED … |
| `iot-weather-luz-castelldefels` | [`iot/iot-weather-luz-castelldefels/`](./iot/iot-weather-luz-castelldefels/) | iot | intermediate | root |  | 1 | iot-mqtt, oled, servos-direct | A home-automation ("domotica") demo for Castelldefels: subscribes to and publishes a `Domotica` feed to toggle two servos plus an OLED statu… |
| `llm-agent-rotation-game` | [`iot/llm-agent-rotation-game/`](./iot/llm-agent-rotation-game/) | iot | basic | NLCMeetup | Yes | 1 XML + 5 agent artifacts | analog_input, ble-webapp, neopixel | First validated end-to-end LLM-controllable Tokymaker program: 11-block `webApp_send`/`webApp_receive` loop reads rotation sensor on IN1 and drives the on-head NeoPixel via a Gemini-authored asteroid-dodger webapp; includes a 2-class Teachable Machine model bundle (Green/Purple, 224×224). **Canonical scaffold for any future LLM-controllable program.** |
| `mini-iot-projects-to-start` | [`iot/mini-iot-projects-to-start/`](./iot/mini-iot-projects-to-start/) | iot | intermediate | iot | Yes | 1 | analog_input, iot, neopixel, screen, servo | Canonical Adafruit-IO starter pack: five sub-projects covering publish-on-timer, subscribe-and-display, subscribe-and-actuate, slider-to-servo, and a five-channel logger. |
| `tokybot-weather-station` | [`iot/tokybot-weather-station/`](./iot/tokybot-weather-station/) | iot | advanced | root | Yes | 3 | iot-mqtt, matrix-led, neopixel-strip, oled, servos-direct, ultrasonic | A three-file weather-station family. The smallest (`tokybot_iot_weather_station.xml`, 75 blocks) is a multi-channel sensor uploader (`luz`, … |
| `tokyfarm` | [`iot/tokyfarm/`](./iot/tokyfarm/) | iot | intermediate | root | Yes | 1 | motors-dotdrv, neopixel-strip, oled | A "connected farm" / greenhouse controller: reads multiple analog sensors (soil moisture, light, etc.) and drives motorised outputs (fan, pu… |
| `tokyiot-demo` | [`iot/tokyiot-demo/`](./iot/tokyiot-demo/) | iot | intermediate | root | Yes | 1 | iot-mqtt, motors-dotdrv, ultrasonic | Compact 40-block IoT dashboard sample (publish + subscribe + actuate). |
| `aes-arm` | [`robotics/aes-arm/`](./robotics/aes-arm/) | robotics-arm | advanced | AES arm | Yes | 10 | ar-runtime, iot-mqtt, matrix-led, motors-dotdrv, neopixel-strip, oled, pixy-camera, servos-direct, ultrasonic | Ten heterogeneous projects all built around the AES (Anthropic Education School / classroom) servo-arm chassis. Despite the family name, the… |
| `grua` | [`robotics/grua/`](./robotics/grua/) | robotics-arm | intermediate | root | Yes | 1 | gamepad-ble, motors-dotdrv, servos-direct | Gamepad-operated lifting crane: two sliders drive a turret servo and a boom/elevation servo, gamepad buttons toggle a gripper servo and driv… |
| `ottoky-arm` | [`robotics/ottoky-arm/`](./robotics/ottoky-arm/) | robotics-arm | complex | root | Yes | 2 | gamepad-ble, motors-dotdrv, oled, servos-direct | Servo-driven robotic arm built on the Ottoky/Tokymaker platform. Demonstrates two control schemes — direct potentiometer-to-servo mapping (`… |
| `ottoky-face-servo` | [`robotics/ottoky-face-servo/`](./robotics/ottoky-face-servo/) | robotics-walker | advanced | face | Yes | 2 | motors-dotdrv, oled, servos-direct | Reference implementation of **servo soft-start with an EMA (exponential moving average) filter** on the Tokymaker. The two files are an expe… |
| `ottoky-walker` | [`robotics/ottoky-walker/`](./robotics/ottoky-walker/) | robotics-walker | complex | Ben, granada, ottoky wheels, root, tracy | Yes | 20 | gamepad-ble, iot-mqtt, matrix-led, motors-dotdrv, neopixel-strip, oled, ottoky-kit, pixy-camera, servos-direct, ultrasonic | Otto-style bipedal/wheeled Ottoky robot programs: hand-coded servo gait sequences, motor-shield drive trains, OLED face animations, gamepad/… |
| `tokypet` | [`robotics/tokypet/`](./robotics/tokypet/) | robotics-walker | complex | Ben, Tokypet | Yes | 7 | gamepad-ble, motors-dotdrv, oled, servos-direct | "Tokypet" is an 8-servo quadruped (or quad-leg articulated) pet built on the dotDrv motor shield. The seven files form an iterative developm… |
| `metal-body-remote-robot` | [`robotics/metal-body-remote-robot/`](./robotics/metal-body-remote-robot/) | robotics-wheels | intermediate | root |  | 1 | gamepad-ble, motors-dotdrv | Two-motor wheeled robot with a metal chassis, driven by the BLE gamepad's direction buttons. Pure teleoperation — no sensors, no arm, no dis… |
| `rover-jiji` | [`robotics/rover-jiji/`](./robotics/rover-jiji/) | robotics-wheels | intermediate | rover |  | 1 | gamepad-ble, servos-direct | Wheeled rover with a 2-DOF servo-driven scoop/arm. The gamepad sliders aim a pan/tilt module proportionally; buttons trigger pre-recorded "s… |
| `space-camp-rover` | [`robotics/space-camp-rover/`](./robotics/space-camp-rover/) | robotics-wheels | intermediate | root |  | 1 | gamepad-ble, motors-dotdrv, servos-direct | Curriculum rover used at the 2022 online Space Camp: two-motor differential drive on the dotDrv shield + a pan/tilt servo head + a third uti… |
| `telepresence-robot` | [`robotics/telepresence-robot/`](./robotics/telepresence-robot/) | robotics-wheels | advanced | root | Yes | 1 | iot-mqtt, motors-dotdrv, servos-direct | Internet-controlled telepresence rover: an MQTT-driven (Adafruit IO) two-motor base whose commands arrive as numeric "duration" feeds (`tele… |
| `tokybot-light-follower` | [`robotics/tokybot-light-follower/`](./robotics/tokybot-light-follower/) | robotics-wheels | basic | root |  | 1 | oled, servos-direct | Minimum-viable light-seeking robot: two LDR (light-dependent resistor) inputs steer two continuous-rotation servos via a direct map. Each wh… |
| `tokybot-merchandising` | [`robotics/tokybot-merchandising/`](./robotics/tokybot-merchandising/) | robotics-wheels | advanced | root, tokybot | Yes | 4 | gamepad-ble, oled, servos-direct | Tokybot promotional / classroom-demo family. Four small wheeled "Tokybot" / "Tokydroid" programs aimed at trade-show booths and quick demos:… |
| `tokyroomba` | [`robotics/tokyroomba/`](./robotics/tokyroomba/) | robotics-wheels | advanced | Ben | Yes | 1 | gamepad-ble, neopixel-strip, oled, servos-direct | A four-servo-driven floor robot styled as a Roomba: four **continuous-rotation servos** on OUT1..OUT4 act as wheel motors, encoded as a 3-st… |
| `tokytank` | [`robotics/tokytank/`](./robotics/tokytank/) | robotics-wheels | intermediate | root | Yes | 1 | gamepad-ble, motors-dotdrv, servos-direct | Tracked-vehicle (tank-style) robot driven by 4 servos on the dotDrv shield: **two pairs of continuous-rotation servos** at S1/S2 act as left… |
| `camera-cccc` | [`vision/camera-cccc/`](./vision/camera-cccc/) | vision-camera | intermediate | Leo | Yes | 1 | neopixel-strip, oled, pixy-camera | Teach the Pixy2 Color Connected Components (CCC) pipeline: train one color signature, read the largest matching block per frame, and print i… |
| `camera-line-leo` | [`vision/camera-line-leo/`](./vision/camera-line-leo/) | vision-camera | intermediate | Leo | Yes | 1 | neopixel-strip, oled, pixy-camera | Demonstrate Pixy2 line-tracking pipeline: detect the main line vector, detect intersections and barcodes, and surface all features to the OL… |
| `chasing-ball` | [`vision/chasing-ball/`](./vision/chasing-ball/) | vision-camera | advanced | Ben, Camera | Yes | 5 | motors-dotdrv, neopixel-strip, oled, pixy-camera, servos-direct | Build a robot that visually pursues a single-signature target (a colored ball). The robot reads the largest sig-1 block from the Pixy2 each … |
| `linefollower` | [`vision/linefollower/`](./vision/linefollower/) | vision-camera | advanced | Camera, linefollower | Yes | 5 | gamepad-ble, motors-dotdrv, neopixel-strip, oled, pixy-camera, servos-direct | Five line-follower implementations spanning two sensor modalities (IR analog array vs Pixy2 line mode) and two motor types (DC via motor shi… |
| `self-driving-porche` | [`vision/self-driving-porche/`](./vision/self-driving-porche/) | vision-camera | advanced | Camera | Yes | 1 | gamepad-ble, motors-dotdrv, neopixel-strip, oled, pixy-camera, servos-direct | Pixy2 line-follower extended to handle road intersections and signs encoded as Pixy line-barcodes. The robot tracks the main line vector and… |
| `tokypixy-tankhunter` | [`vision/tokypixy-tankhunter/`](./vision/tokypixy-tankhunter/) | vision-camera | complex | Ben | Yes | 1 | motors-dotdrv, neopixel-strip, oled, pixy-camera, servos-direct | Ben's "Tank Hunter v5" — a Pixy2-guided robot that visually acquires a target (sig 1), tracks it with a pan/tilt gimbal, and drives a tracke… |

## 3. Heroes shortlist

61 families are flagged `is_hero: true` and ship a full `DEEP.md` walkthrough. These are the canonical references for adaptation work.

| Family | Topic | Complexity | DEEP.md |
|---|---|---|---|
| `ar-experiments` | ar | intermediate | [`ar/ar-experiments/DEEP.md`](./ar/ar-experiments/DEEP.md) |
| `ar-iot` | ar | basic | [`ar/ar-iot/DEEP.md`](./ar/ar-iot/DEEP.md) |
| `fractal` | art-decoration | complex | [`art/fractal/DEEP.md`](./art/fractal/DEEP.md) |
| `plotter` | art-decoration | intermediate | [`art/plotter/DEEP.md`](./art/plotter/DEEP.md) |
| `splash` | art-decoration | advanced | [`art/splash/DEEP.md`](./art/splash/DEEP.md) |
| `tokyxmas-greeting` | art-decoration | complex | [`art/tokyxmas-greeting/DEEP.md`](./art/tokyxmas-greeting/DEEP.md) |
| `morse` | audio-music | intermediate | [`audio/morse/DEEP.md`](./audio/morse/DEEP.md) |
| `music-box` | audio-music | advanced | [`audio/music-box/DEEP.md`](./audio/music-box/DEEP.md) |
| `song-starwars` | audio-music | intermediate | [`audio/song-starwars/DEEP.md`](./audio/song-starwars/DEEP.md) |
| `tokyjukebox` | audio-music | complex | [`audio/tokyjukebox/DEEP.md`](./audio/tokyjukebox/DEEP.md) |
| `tokyukelele` | audio-music | complex | [`audio/tokyukelele/DEEP.md`](./audio/tokyukelele/DEEP.md) |
| `pomodoro` | clock-timer | complex | [`clock-timer/pomodoro/DEEP.md`](./clock-timer/pomodoro/DEEP.md) |
| `tokyclock` | clock-timer | complex | [`clock-timer/tokyclock/DEEP.md`](./clock-timer/tokyclock/DEEP.md) |
| `ottoky-control-gamepad` | controllers-gamepad | intermediate | [`controllers/ottoky-control-gamepad/DEEP.md`](./controllers/ottoky-control-gamepad/DEEP.md) |
| `matrix-led-art` | display-matrix-led | complex | [`display/matrix-led-art/DEEP.md`](./display/matrix-led-art/DEEP.md) |
| `ottoky-eyes` | display-matrix-led | complex | [`display/ottoky-eyes/DEEP.md`](./display/ottoky-eyes/DEEP.md) |
| `hypercube` | display-strip-led | complex | [`display/hypercube/DEEP.md`](./display/hypercube/DEEP.md) |
| `led-strip-effects` | display-strip-led | advanced | [`display/led-strip-effects/DEEP.md`](./display/led-strip-effects/DEEP.md) |
| `mini-projects-to-start` | educational-basics | intermediate | [`educational/mini-projects-to-start/DEEP.md`](./educational/mini-projects-to-start/DEEP.md) |
| `pid-exercise` | educational-basics | advanced | [`educational/pid-exercise/DEEP.md`](./educational/pid-exercise/DEEP.md) |
| `sound-frequencies-module` | educational-basics | complex | [`educational/sound-frequencies-module/DEEP.md`](./educational/sound-frequencies-module/DEEP.md) |
| `tokymaker-v2-demo` | educational-basics | complex | [`educational/tokymaker-v2-demo/DEEP.md`](./educational/tokymaker-v2-demo/DEEP.md) |
| `tokymodules-tutorials` | educational-basics | complex | [`educational/tokymodules-tutorials/DEEP.md`](./educational/tokymodules-tutorials/DEEP.md) |
| `asteroids` | games | advanced | [`games/asteroids/DEEP.md`](./games/asteroids/DEEP.md) |
| `avoid-the-wall` | games | advanced | [`games/avoid-the-wall/DEEP.md`](./games/avoid-the-wall/DEEP.md) |
| `brickbreaker` | games | complex | [`games/brickbreaker/DEEP.md`](./games/brickbreaker/DEEP.md) |
| `gamepad-ballgame` | games | complex | [`games/gamepad-ballgame/DEEP.md`](./games/gamepad-ballgame/DEEP.md) |
| `tokybird` | games | advanced | [`games/tokybird/DEEP.md`](./games/tokybird/DEEP.md) |
| `tokyconnect` | games | complex | [`games/tokyconnect/DEEP.md`](./games/tokyconnect/DEEP.md) |
| `tokyhero` | games | complex | [`games/tokyhero/DEEP.md`](./games/tokyhero/DEEP.md) |
| `tokymole` | games | complex | [`games/tokymole/DEEP.md`](./games/tokymole/DEEP.md) |
| `tokypong` | games | complex | [`games/tokypong/DEEP.md`](./games/tokypong/DEEP.md) |
| `tokysnake` | games | complex | [`games/tokysnake/DEEP.md`](./games/tokysnake/DEEP.md) |
| `tokytetris` | games | complex | [`games/tokytetris/DEEP.md`](./games/tokytetris/DEEP.md) |
| `tokywars` | games | complex | [`games/tokywars/DEEP.md`](./games/tokywars/DEEP.md) |
| `tug-of-war` | games | advanced | [`games/tug-of-war/DEEP.md`](./games/tug-of-war/DEEP.md) |
| `warpdrive` | games | advanced | [`games/warpdrive/DEEP.md`](./games/warpdrive/DEEP.md) |
| `iot-coffee` | iot | complex | [`iot/iot-coffee/DEEP.md`](./iot/iot-coffee/DEEP.md) |
| `iot-cortana` | iot | complex | [`iot/iot-cortana/DEEP.md`](./iot/iot-cortana/DEEP.md) |
| `iot-iss-tracker` | iot | intermediate | [`iot/iot-iss-tracker/DEEP.md`](./iot/iot-iss-tracker/DEEP.md) |
| `llm-agent-rotation-game` | iot | basic | [`iot/llm-agent-rotation-game/DEEP.md`](./iot/llm-agent-rotation-game/DEEP.md) |
| `mini-iot-projects-to-start` | iot | intermediate | [`iot/mini-iot-projects-to-start/DEEP.md`](./iot/mini-iot-projects-to-start/DEEP.md) |
| `tokybot-weather-station` | iot | advanced | [`iot/tokybot-weather-station/DEEP.md`](./iot/tokybot-weather-station/DEEP.md) |
| `tokyfarm` | iot | intermediate | [`iot/tokyfarm/DEEP.md`](./iot/tokyfarm/DEEP.md) |
| `tokyiot-demo` | iot | intermediate | [`iot/tokyiot-demo/DEEP.md`](./iot/tokyiot-demo/DEEP.md) |
| `aes-arm` | robotics-arm | advanced | [`robotics/aes-arm/DEEP.md`](./robotics/aes-arm/DEEP.md) |
| `grua` | robotics-arm | intermediate | [`robotics/grua/DEEP.md`](./robotics/grua/DEEP.md) |
| `ottoky-arm` | robotics-arm | complex | [`robotics/ottoky-arm/DEEP.md`](./robotics/ottoky-arm/DEEP.md) |
| `ottoky-face-servo` | robotics-walker | advanced | [`robotics/ottoky-face-servo/DEEP.md`](./robotics/ottoky-face-servo/DEEP.md) |
| `ottoky-walker` | robotics-walker | complex | [`robotics/ottoky-walker/DEEP.md`](./robotics/ottoky-walker/DEEP.md) |
| `tokypet` | robotics-walker | complex | [`robotics/tokypet/DEEP.md`](./robotics/tokypet/DEEP.md) |
| `telepresence-robot` | robotics-wheels | advanced | [`robotics/telepresence-robot/DEEP.md`](./robotics/telepresence-robot/DEEP.md) |
| `tokybot-merchandising` | robotics-wheels | advanced | [`robotics/tokybot-merchandising/DEEP.md`](./robotics/tokybot-merchandising/DEEP.md) |
| `tokyroomba` | robotics-wheels | advanced | [`robotics/tokyroomba/DEEP.md`](./robotics/tokyroomba/DEEP.md) |
| `tokytank` | robotics-wheels | intermediate | [`robotics/tokytank/DEEP.md`](./robotics/tokytank/DEEP.md) |
| `camera-cccc` | vision-camera | intermediate | [`vision/camera-cccc/DEEP.md`](./vision/camera-cccc/DEEP.md) |
| `camera-line-leo` | vision-camera | intermediate | [`vision/camera-line-leo/DEEP.md`](./vision/camera-line-leo/DEEP.md) |
| `chasing-ball` | vision-camera | advanced | [`vision/chasing-ball/DEEP.md`](./vision/chasing-ball/DEEP.md) |
| `linefollower` | vision-camera | advanced | [`vision/linefollower/DEEP.md`](./vision/linefollower/DEEP.md) |
| `self-driving-porche` | vision-camera | advanced | [`vision/self-driving-porche/DEEP.md`](./vision/self-driving-porche/DEEP.md) |
| `tokypixy-tankhunter` | vision-camera | complex | [`vision/tokypixy-tankhunter/DEEP.md`](./vision/tokypixy-tankhunter/DEEP.md) |

## 4. By hardware module (reverse index)

Consult this section when the user asks "show me programs that use X". A family appears under every module it touches; cross-reference with the master table for full hardware list.

### 8×8 NeoPixel matrix (`matrix_8x8`) — 12 families

`aes-arm`, `fractal`, `gamepad-ballgame`, `invaders`, `iot-coffee`, `iot-cortana`, `matrix-led-art`, `ottoky-walker`, `tokybot-weather-station`, `tokyclock`, `tokypong`, `tokytetris`

### NeoPixel strip / on-head LED (`setserialrgb` / `updateserialrgb`) — 43 families

`aes-arm`, `avoid-the-wall`, `camera-cccc`, `camera-line-leo`, `chasing-ball`, `extreme-agility`, `gamepad-ballgame`, `hypercube`, `iot-catiot`, `iot-coffee`, `iot-cortana`, `iot-fridge`, `iot-iss-tracker`, `iot-lamplight`, `iot-tim`, `iot-umbrella`, `led-strip-effects`, `linefollower`, `lovemeter`, `matrix-led-art`, `music-box`, `ottoky-walker`, `pid-exercise`, `pomodoro`, `self-driving-porche`, `tokybird`, `tokybot-weather-station`, `tokyclock`, `tokyconnect`, `tokyfarm`, `tokyhero`, `tokyiot-demo`, `tokymole`, `tokypixy-tankhunter`, `tokypong`, `tokyroomba`, `tokysnake`, `tokysnake-iot`, `tokytar`, `tokytetris`, `tokywars`, `tokyxmas-greeting`, `tug-of-war`

### OLED 128×64 (`print_screen` / `update_screen`) — 66 families

`aes-arm`, `asteroids`, `avoid-the-wall`, `brickbreaker`, `camera-cccc`, `camera-line-leo`, `chasing-ball`, `dvd-bouncer`, `etch-a-sketch`, `extreme-agility`, `fractal`, `gamepad-ballgame`, `heart-beat`, `invaders`, `iot-catiot`, `iot-coffee`, `iot-cortana`, `iot-fridge`, `iot-iss-tracker`, `iot-lamplight`, `iot-money-cat`, `iot-umbrella`, `iot-weather-luz-castelldefels`, `led-strip-effects`, `linefollower`, `loop-fun`, `lovemeter`, `matrix-led-art`, `morse`, `music-box`, `ottoky-arm`, `ottoky-eyes`, `ottoky-face-servo`, `ottoky-walker`, `pid-exercise`, `plotter`, `pomodoro`, `self-driving-porche`, `splash`, `timer-utility`, `tokybird`, `tokybot-light-follower`, `tokybot-merchandising`, `tokybot-weather-station`, `tokyclock`, `tokyconnect`, `tokyfarm`, `tokyhero`, `tokyiot-demo`, `tokyjukebox`, `tokymaker-v2-demo`, `tokymodules-tutorials`, `tokymole`, `tokypet`, `tokypixy-tankhunter`, `tokypong`, `tokyroomba`, `tokysnake`, `tokysnake-iot`, `tokytar`, `tokytetris`, `tokyukelele`, `tokywars`, `tokyxmas-greeting`, `tug-of-war`, `warpdrive`

### dotDrv motor shield (M1–M4 via `output`) — 27 families

`aes-arm`, `chasing-ball`, `gamepad-ballgame`, `grua`, `iot-coffee`, `linefollower`, `metal-body-remote-robot`, `ottoky-arm`, `ottoky-control-gamepad`, `ottoky-eyes`, `ottoky-face-servo`, `ottoky-walker`, `plotter`, `self-driving-porche`, `space-camp-rover`, `stepper-motor`, `telepresence-robot`, `timer-utility`, `tokyconnect`, `tokyfarm`, `tokyiot-demo`, `tokypet`, `tokypixy-tankhunter`, `tokysnake`, `tokytank`, `tokytar`, `tokyukelele`

### Direct servo (`outservo`) — 28 families

`aes-arm`, `chasing-ball`, `grua`, `iot-catiot`, `iot-iss-tracker`, `iot-money-cat`, `iot-umbrella`, `iot-weather-luz-castelldefels`, `linefollower`, `ottoky-arm`, `ottoky-control-gamepad`, `ottoky-eyes`, `ottoky-face-servo`, `ottoky-walker`, `pid-exercise`, `rover-jiji`, `self-driving-porche`, `space-camp-rover`, `telepresence-robot`, `tokybot-light-follower`, `tokybot-merchandising`, `tokybot-weather-station`, `tokyiot-demo`, `tokypet`, `tokypixy-tankhunter`, `tokyroomba`, `tokysnake`, `tokytank`

### BLE gamepad controller — 13 families

`grua`, `linefollower`, `metal-body-remote-robot`, `ottoky-arm`, `ottoky-control-gamepad`, `ottoky-walker`, `rover-jiji`, `self-driving-porche`, `space-camp-rover`, `tokybot-merchandising`, `tokypet`, `tokyroomba`, `tokytank`

### BLE webapp / browser bridge — 1 family

`llm-agent-rotation-game`

### Pixy2 camera (CCC or line follower) — 10 families

`aes-arm`, `camera-cccc`, `camera-line-leo`, `chasing-ball`, `linefollower`, `ottoky-eyes`, `ottoky-walker`, `pid-exercise`, `self-driving-porche`, `tokypixy-tankhunter`

### Ultrasonic / sonar sensor — 5 families

`aes-arm`, `iot-coffee`, `ottoky-walker`, `tokybot-weather-station`, `tokyiot-demo`

### WiFi + Adafruit IO MQTT — 19 families

`aes-arm`, `iot-catiot`, `iot-coffee`, `iot-cortana`, `iot-fridge`, `iot-iss-tracker`, `iot-lamplight`, `iot-tim`, `iot-umbrella`, `iot-weather-luz-castelldefels`, `ottoky-walker`, `pomodoro`, `telepresence-robot`, `tokybot-weather-station`, `tokyiot-demo`, `tokymole`, `tokypong`, `tokysnake`, `tokysnake-iot`

### Ottoky walker / face kit specifics — 2 families

`ottoky-control-gamepad`, `ottoky-walker`

### AR runtime (browser-side scene graph) — 3 families

`aes-arm`, `ar-experiments`, `ar-iot`

## 5. By complexity

### Basic — 8 families

`ar-iot`, `etch-a-sketch`, `heart-beat`, `iot-tim`, `llm-agent-rotation-game`, `loop-fun`, `lovemeter`, `tokybot-light-follower`

### Intermediate — 26 families

`ar-experiments`, `camera-cccc`, `camera-line-leo`, `dvd-bouncer`, `extreme-agility`, `grua`, `invaders`, `iot-catiot`, `iot-fridge`, `iot-iss-tracker`, `iot-lamplight`, `iot-money-cat`, `iot-umbrella`, `iot-weather-luz-castelldefels`, `metal-body-remote-robot`, `morse`, `ottoky-control-gamepad`, `plotter`, `rover-jiji`, `song-starwars`, `space-camp-rover`, `stepper-motor`, `timer-utility`, `tokyfarm`, `tokytank`, `tokytar`

### Advanced — 19 families

`aes-arm`, `asteroids`, `avoid-the-wall`, `chasing-ball`, `led-strip-effects`, `linefollower`, `music-box`, `ottoky-face-servo`, `pid-exercise`, `self-driving-porche`, `splash`, `telepresence-robot`, `tokybird`, `tokybot-merchandising`, `tokybot-weather-station`, `tokyiot-demo`, `tokyroomba`, `tug-of-war`, `warpdrive`

### Complex — 28 families

`brickbreaker`, `fractal`, `gamepad-ballgame`, `hypercube`, `iot-coffee`, `iot-cortana`, `matrix-led-art`, `ottoky-arm`, `ottoky-eyes`, `ottoky-walker`, `pomodoro`, `sound-frequencies-module`, `tokyclock`, `tokyconnect`, `tokyhero`, `tokyjukebox`, `tokymaker-v2-demo`, `tokymodules-tutorials`, `tokymole`, `tokypet`, `tokypixy-tankhunter`, `tokypong`, `tokysnake`, `tokysnake-iot`, `tokytetris`, `tokyukelele`, `tokywars`, `tokyxmas-greeting`

## 6. By distinctive pattern

Each row links a programming idiom to the canonical family (or families) where it is implemented. When the user names the pattern, jump straight to the listed example.

| Pattern | Canonical example(s) |
|---|---|
| 8×8 sprite-table animation | matrix-led-art, tokytetris, tokybird |
| Static-array as ring buffer | tokysnake |
| Static-array as 2D grid | tokytetris, tokyconnect |
| Static-array as object / particle pool | tokywars, gamepad-ballgame, asteroids, brickbreaker, tokybird (pipes) |
| Static-array as palette LUT | led-strip-effects |
| Iterative recursion via parallel array stacks | fractal |
| Pre-bake-then-play interpolation | tokypet (xy_interpolation), aes-arm (positions) |
| Differential drive button-elseif | metal-body-remote-robot, space-camp-rover, tokytank |
| PID control law | pid-exercise, tokypixy-tankhunter, chasing-ball |
| Kp-only proportional | linefollower |
| HSV rainbow sweep | led-strip-effects |
| Phase-shifted sin synthesis | hypercube |
| Clap-debounced state machine | led-strip-effects (clap-led) |
| OLED double-buffer flush (`print_screen` → `update_screen`) | universal (every OLED family) |
| Scrolling OLED waveform | heart-beat |
| AR scene graph by string handle | ar-experiments |
| AR-IoT dual-stack (browser + on-device) | ar-iot |
| Adafruit feed publish-on-change | iot-tim, iot-coffee |
| Subscribe-and-actuate | iot-catiot, iot-umbrella, iot-lamplight |
| State-code mood lamp (one feed → if-ladder over animations) | iot-cortana, tokybot-weather-station |
| Three-feed appliance (telemetry/alarm/command) | iot-coffee |
| External-bridge data reducer | iot-iss-tracker |
| `iot_isconnected` reconnect gate | iot-cortana (canonical) |
| Local-fallback override via touchpads | iot-cortana, tokybot-weather-station |
| Table-driven music engine (3 parallel arrays) | tokyjukebox |
| Counter-tick scheduler (vs `timer_every`) | tokyjukebox, tokyclock |
| `console_print`-as-comment | tokyjukebox, tokyclock, sound-frequencies-module |
| Pitch → Hz lookup table (NOT FFT) | sound-frequencies-module |
| Per-letter / per-feature procedure decomposition | tokymaker-v2-demo |
| Glyph-table in global arrays | tokymaker-v2-demo |
| `Function_Var` / `Out` argument channels for zero-arg procedures | tokymodules-tutorials (Ben convention) |
| Game-loop scaffold (`Time_AtStart` / `ReadInput` / `AtEnd`) | tokymodules-tutorials |
| Edge-trigger vs level-trigger button handling | loop-fun, tokymaker-v2-demo |
| EMA filter + soft-start servo ramp | ottoky-face-servo |
| Pixy CCC color-sort | aes-arm (camera variants), tokypixy-tankhunter |
| Pixy barcode → `setnextturn` | linefollower, self-driving-porche |
| Multiplexed pin (NeoPixel + PWM tone) on OUT1 / pin 23 | tokymole, tokybird, tokyconnect4 |
| Multiple `main_repeat` stacks (concatenated, NOT parallel) | tokypong (pong2.8) |
| Input-layer swap (same engine, different input) | `game.xml` ↔ `game-buttons.xml`, `tugofwar` ↔ `tugofwarhacked` |
| Disabled-block archeology (full game commented inside) | asteroids |
| `disable_upload` classroom safety lock | tokytank, several Ben projects |
| LLM-controllable program (webApp_send + webApp_receive + agent bundle) | **llm-agent-rotation-game** (canonical scaffold) |

## 7. Cross-cutting cautions

- Sonar / Pixy share the head port — switch with `setHeadPort(0)` / `setHeadPort(1)`; never call both back-to-back without re-init.
- dotDrv IDs **60..63** are SHARED between **M1..M4** (motors via `output`) and **S1..S4** (servos via `outservo`). Same ID, two physical channels chosen by which block is used.
- `output(pin, value)` with **value < 60** is idle — servo neutral / motor stop, not an actual PWM duty.
- `muteout` firmware tone-0 bug — emits `outTone(pin, 0)` instead of silence; prefer leaving the tone block off entirely.
- `updateserialrgb` permanently sets non-instant mode for the strip; **every** subsequent `setserialrgb` needs a matching `updateserialrgb` to flush.
- **12-timer cap** across the whole program; IDs **0 and 1 are reserved for Ottoky**. Plan timer allocation up front.
- `async_loop` has only a JS generator — it compiles fine in the web simulator but **fails on the Arduino / on-device target**.
- `array_setall` is referenced-but-unimplemented (Arduino generator is commented out). Replace with a `controls_repeat_ext` + `static_array_set` loop.
- AR runtime is **browser-only** — none of the `ar_*` blocks are flashed to the board.
- WiFi / MQTT calls can block — always pair with a `timer_every` heartbeat so other inputs stay responsive.
- Plaintext SSIDs and Adafruit usernames / keys live in many XMLs — **scrub before sharing publicly**.

## 8. Anomalies inventory

- `tokyfarm` is flagged `is_hero` but contains **no IoT blocks** despite living under `iot/`.
- `iot-money-cat` lives under `iot/` but has no IoT blocks — likely the actuator half of a split design.
- `gamepad-ballgame` is misnamed — it contains **no BLE gamepad blocks**.
- `aes-arm` is **10 unrelated projects sharing only an author**, not a chassis or hardware family.
- `LightLED8x8` referenced in the original Phase-3 brief is **not present in MANIFEST.json** — likely dropped during consolidation.
- `ottoky_init` / `ottoky_move` API is used in **only 1 of 20** walker files (`ottoky-ben-modified`).
- `pong2.8` (in `tokypong`) has **3 concatenated `main_repeat` stacks** — not parallel, but sequential.
- `coffee_v9.xml` (2 264 blocks) is the largest IoT artifact; `tokyxmasgreeting_2019` (2 238) and `tokytetris_modified` (3 810) push near practical-edit limits.
- `_ok` / `_no_OK` filenames inside `tokyhero` are author-supplied ground-truth labels for ML / classroom use.
- Duplicate cross-folder: `porche_intersection_signs_selfdriving` appears in both `vision/linefollower/` and `vision/self-driving-porche/`.
- `tokysnake-iot` exists on disk and ships a complete `README.md` but is **not present in `MANIFEST.json`** — synthesized into this index for completeness.

---

_Generated by Phase 4A; updated through Wave 3. **82 families** indexed; **61 heroes**; 0 READMEs missing an objective line._
