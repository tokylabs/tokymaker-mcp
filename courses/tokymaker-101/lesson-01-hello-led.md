# Lesson 1 — Make a Light Blink

> **Course:** Tokymaker 101 · **Module 1: First Lights & Sounds** · **~10 min**
> **Distilled automatically from KB family `hello-led`** (objective, concept,
> code, and "your turn" all come straight from the family's README/DEEP —
> nothing here was hand-written from scratch).

---

## 🎯 What you'll learn
How to turn the light on the front of your Tokymaker on and off by itself —
making it **blink**. This is the "Hello, World!" of electronics: the first
thing every maker builds.

## 🧰 What you need
- Your Tokymaker. **That's it** — the blinking light (a NeoPixel) is built into
  the head, so nothing to plug in.

## 💡 The big idea
A computer does exactly what you tell it, *in order, over and over.* To make a
light blink, you tell the Tokymaker:

> turn the light **on** → wait a moment → turn it **off** → wait a moment → *(repeat forever)*

That "wait a moment" is the secret. Without the waits, the light switches on and
off thousands of times a second — too fast for your eyes, so it just looks dimly
on. The pauses are what make a blink you can *see*.

## 🧩 The program
Six blocks, inside a **repeat forever** loop:

```
repeat forever:
    set head light → RED        ← turn it on
    wait 400 ms                  ← let your eye see it
    set head light → OFF (0,0,0) ← turn it off
    wait 400 ms                  ← let your eye see the dark
```

The block that sets the light is `setserialrgb` — you give it three numbers,
**R**ed, **G**reen, **B**lue (each 0–100). `100, 0, 0` is full red. `0, 0, 0`
is off.

## ▶️ Try it
Say to your Tokymaker assistant: **"Flash the hello-led program to my board."**
Watch the head light blink red, on and off, about once a second.

✅ **Check:** Is the light blinking? If it's *solid* on, the "off" step or a
wait is missing. If it's *dark*, make sure the board is on and connected.

## 🙌 Your turn (challenge)
Try one change and re-flash:
1. **Change the colour** — make it blink **blue** instead of red. *(Hint: blue
   is `0, 0, 100`.)*
2. **Change the speed** — make it blink *faster* by lowering the wait from 400
   to 100.
3. **Make it solid** — remove the "off" step. What happens? Why?

Ask your assistant: *"Change hello-led to blink blue twice as fast"* — and watch
it rebuild and re-flash your version.

## 🔁 What just happened
- A **loop** (`repeat forever`) runs the same steps endlessly — the heartbeat of
  almost every program.
- **`setserialrgb`** controls a colour light with three 0–100 numbers (R, G, B).
- A **wait** (`delay`) is what makes change *visible* to humans.

You now know the pattern behind every animation, every flashing alert, every
"breathing" light you'll ever build.

## ➡️ Next
**Lesson 2 — Make a Sound** (`hello-sound`): the same loop idea, but now the
Tokymaker *beeps*. You'll reuse "repeat forever" and "wait" — and add one new
block.
