# TokyMole

**Topic:** games · **Secondary:** iot, audio-music · **Complexity:** complex · **Author(s):** Ben · **Files:** 1

## Objective
Whack-a-Mole game. Moles "pop up" — represented by lit cells, score messages, and `playnote` chirps — and the player must press the correct input (IN1..IN5) before they retract. Score is published to Adafruit IO over MQTT for a remote scoreboard, gated by `iot_isconnected` so offline play still works.

## Hardware required
- OLED via `print_screen`, `screen_setcursor`, `screen_settextsize`, `screen_drawcircle`, `update_screen` — score + mole indicators
- Five analog inputs IN1..IN5 (`input_number` values 34, 33, 32, 39, 35) — one per mole hole, via `read_input`
- NeoPixel via `setserialrgb` (3 calls) / `clrserialrgb` (9) on OUT1=23 + on-head pin 18 — visual mole indicator
- Audio via `playnote` (18 calls), `playtone` (5), `muteout` (1) on OUT1=23 — chirps and tones for hits/misses
- WiFi + Adafruit IO via `wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iotplatform_getdata`, `iot_isconnected`

## Key blocks used
- `main_repeat` — single top loop
- `read_input` × 5 (IN1..IN5) — one per "hole"
- `playnote` × 18 — main feedback channel: distinct notes for hit / miss / round-start
- `playtone` × 5 — alternate buzz for certain events
- `muteout` × 1 — silence
- `setserialrgb` / `clrserialrgb` — light the active mole
- `procedures_defnoreturn` × 9 + `procedures_callnoreturn` × 13 — `spawnMole`, `playHit`, `playMiss`, `publishScore`, etc.
- `static_array_set` (14) / `static_array_get` (13) — mole timing / score history
- `iot_isconnected`, `iotplatform_publish` — IoT scoreboard
- `repeat_counter` (32×) — frame timing
- `console_print` × 70 — diagnostic logging

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tokymole_v5_sept10c_4.3.xml` | 1055 | Ben v5, Sept 10. Single file in this family. |

## MCP relevance
- Clean **multi-input reaction game** template — one `read_input` per hole, thresholded.
- Demonstrates **layered audio feedback** with `playnote` (musical notes for hit/miss tunes) plus `playtone` for higher-frequency buzz events.
- Good reference for **IoT scoreboard pattern** — `iotplatform_publish("mole_score", score)` gated by `iot_isconnected`.
- Shows **procedural decomposition for a game**: 9 procedures cover spawning, scoring, audio, and publish.
- Pattern: `playnote` then `delayms` then `muteout` for controlled-duration tones (vs the tokybird "no-delay" chirp).

## Snippet (most representative)
Pseudo-summary of the per-tick loop:
```text
main_repeat:
  call spawnMoleIfNeeded()      # random pick of hole 1..5 stored in static_array
  for hole in 1..5:
    if mole_active[hole] and read_input(IN_for_hole) > threshold:
      call playHit()              # playnote sequence on OUT1
      score++
      mole_active[hole] = false
    if mole_timeout[hole] expired:
      call playMiss()
      mole_active[hole] = false
  if score_changed and iot_isconnected:
    iotplatform_publish("mole_score", score)
  drawHud()                       # OLED text
```
