# Telepresence Robot
**Topic:** robotics-wheels · **Secondary:** iot · **Complexity:** advanced · **Author(s):** root · **Files:** 1

## Objective
Internet-controlled telepresence rover: an MQTT-driven (Adafruit IO) two-motor base whose commands arrive as numeric "duration" feeds (`telepresence.up/down/left/right/head`). The rover pulses its motors for `feedValue × 30 ms` per direction every 2 s, plus aims a head servo from another feed.

## Hardware required
- Tokymaker + **dotDrv motor shield** (OUT5, battery 1 = 3.7 V).
- **2 DC motors**: M1 (id=60) + M3 (id=62) — differential drive.
- **1 servo**: S1 (id=60) — head pan; addressed as `outservo 60` while M1 is `output 60` (dotDrv dispatches on block type).
- WiFi (`tokylabs / 12345678`) + Adafruit IO account (`Toky`).

## Control surface
**IoT only — no gamepad.** Every 2 s a `timer_every` reads 5 MQTT feeds into vars `up/down/left/right/head`, sets a `flag`, then a per-tick guard executes procedures `up()`, `down()`, `left()`, `right()`, `stop()` in sequence — each one moves for `feedValue * 30 ms` (or *10 for left/right). The head feed feeds `outservo 60 = 150 - head` continuously.

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_getdata`, `dotdrv_init`, `procedures_defnoreturn` (up/down/left/right/stop/head), `timer_every`, `outservo`, `output`, `outputState`, `delayms`.

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/telepresence-robot-4.xml` | 124 | Single version (4th iteration). |

## MCP relevance
The lone IoT-driven rover in this batch — a worked example of **mqttGetData as numeric duration** rather than a discrete command. See DEEP.md.

## Snippet
```cpp
mqttAddSubscribe("telepresence.up"); /* ... + down/left/right/head */
for (;;) {
  if (timerAtEvery(2, 2000)) {
    up = mqttGetData("telepresence.up");
    down = mqttGetData("telepresence.down");
    left = mqttGetData("telepresence.left");
    right = mqttGetData("telepresence.right");
    head = mqttGetData("telepresence.head");
    flag = true;
  }
  if (flag) { up_proc(); down_proc(); left_proc(); right_proc(); flag=false; stop_proc(); }
  outWriteServo(60, 150 - mqttGetData("telepresence.head"));
  delay(50);
}
// up():
dotMotorDirection(0,true); dotMotorSpeed(0,speed);
dotMotorDirection(2,false); dotMotorSpeed(2,speed+6);
delay(mqttGetData("telepresence.up") * 30);
```
