# Rover Jiji (Toverjiji)
**Topic:** robotics-wheels · **Secondary:** controllers-gamepad · **Complexity:** intermediate · **Author(s):** rover · **Files:** 1

## Objective
Wheeled rover with a 2-DOF servo-driven scoop/arm. The gamepad sliders aim a pan/tilt module proportionally; buttons trigger pre-recorded "scoop up" / "scoop down" sweeps and switch between a tracking mode and a centered idle pose.

## Hardware required
- Tokymaker board only — **no dotDrv shield**. All actuators are servos on native OUT pins.
- Servos on OUT1 (pin 23) and OUT2 (pin 26) — pan/tilt head.
- Servos on OUT3 (pin 25) and OUT4 (pin 5) — arm + scoop, driven through animation loops.
- BLE gamepad.

## Control surface
Gamepad. Sliders A/B → pan/tilt servos (OUT1/OUT2) when `state == 1`. Button DOWN/UP (pin 3 / pin 2) trigger a 65-step `controls_repeat_ext` animation that walks `arm` from 0→130 and `scoop` from 90→155 (and the reverse). A `flag` variable prevents re-triggering an animation if it just played. Buttons A/B (pins 0/1) toggle `state` between centered (90/90) and slider-tracking modes.

## Key blocks used
`outservo`, `isGamepadButtonClicked`, `math_mapinput` (slider), `controls_repeat_ext`, `repeat_counter`, `variables_get/set`, `controls_if/elseif/else`, `delayms`.

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/toverjiji1.xml` | 74 | Single version. |

## MCP relevance
Demonstrates **servo-only drive/articulation** (no motor shield), the **state-toggle + flag** debounce pattern for animations, and **scripted move-through-counter** (`repeat_counter × multiplier` to sweep a servo over time).

## Snippet
```cpp
if (isRemoteBtnClicked(3) && flag != 1) {
  for (U16 _cnt_=0; _cnt_<65; _cnt_++) {
    arm   = _cnt_ * 2;        // 0..130
    scoop = 90 + _cnt_;       // 90..155
    outWriteServo(25, arm);
    outWriteServo(5,  scoop);
    delay(20);
  }
  flag = 1;
}
if (state == 1) {
  outWriteServo(23, mapFloat(getSlider(0),0,100, 0,171));
  outWriteServo(26, mapFloat(getSlider(1),0,100, 180,0));
} else { outWriteServo(23,90); outWriteServo(26,90); }
```
