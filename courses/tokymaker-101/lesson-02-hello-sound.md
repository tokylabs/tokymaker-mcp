# Lesson 2 — Make a Sound

> **Course:** Tokymaker 101 · **Module 1: First Lights & Sounds** · **~10 min**
> **Distilled from KB family `hello-sound`.**
> **Builds on Lesson 1:** you'll reuse *repeat forever* and *wait* — and add one
> new block.

---

## 🎯 What you'll learn
How to make your Tokymaker **beep** — and how to change the *pitch* (how high or
low the sound is).

## 🧰 What you need
- Your Tokymaker, with a **buzzer/speaker plugged into OUT1**. *(If your kit
  came with a buzzer, this is the lesson to plug it in.)*

## 💡 The big idea
Sound is just **air wiggling fast**. The faster it wiggles, the *higher* the
note. You tell the Tokymaker how fast to wiggle with a number called the
**frequency**, measured in Hz (wiggles per second):
- **low number** (e.g. 200) → a low, deep tone
- **high number** (e.g. 2000) → a high, squeaky tone

Last lesson you turned a light on and off. This lesson you turn a *sound* on —
with one new block, `play tone`.

## 🧩 The program
```
repeat forever:
    play tone → 500 Hz     ← start a 500-wiggle-per-second note
    wait 15 ms
```

One important surprise: `play tone` **doesn't stop on its own.** It starts the
note and immediately moves on — the sound keeps going until you tell it to play
a *different* tone or to go quiet. (That's different from the light, which
stayed exactly as you set it.)

## ▶️ Try it
Say: **"Flash the hello-sound program to my board."** You should hear a steady
beep at 500 Hz.

✅ **Check:** Hear a tone? If it's silent, make sure the buzzer is in **OUT1**
and the board is on.

## 🙌 Your turn (challenge)
1. **Change the pitch** — make it a *high* squeak (try `2000`) or a *low* hum
   (try `150`).
2. **Make a two-note siren** — set one tone, wait, set a different tone, wait,
   repeat. *(Now you see why the loop matters!)*
3. **Add a beep to Lesson 1** — blink the light AND beep at the same time.

Ask your assistant: *"Make hello-sound alternate between a high and a low note
like a siren."*

## 🔁 What just happened
- **`play tone`** makes sound; the **number is the pitch** (Hz).
- A tone **keeps playing** until you change it — *non-blocking*, in maker-speak.
- You combined a **new block** with the **loop + wait** from Lesson 1. That's how
  every program grows: a few familiar blocks plus one new idea.

## ➡️ Next
**Lesson 3 — Draw on the Screen** (`hello-screen`): you'll make a shape move on
the Tokymaker's little screen, using the same repeat-loop once more.
