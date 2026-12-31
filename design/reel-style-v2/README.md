# Reel style v2

The user reviewed a hand-built x⁴ sample on 2026-12-31 and chose this direction ("voice a is a lot better", "the animations and stuff look good"). These files are the visual, timing and sound reference for building it into the engine. They are not engine code, and that feedback is not approval of any later export.

| File | Use |
|---|---|
| `contact-sheet.jpg` | One frame every three seconds of the chosen sample |
| `approved-words.json` | The script with word timings, as spoken in the chosen sample |
| `draw.js`, `cues.js` | Layout, motion and cue positions of the sample |
| `mix.py` | Sound levels, peak alignment and ducking |
| `sound-sources.json` | Origin and CC0 licence of each recorded sound |

## What the user asked for

- Engaging while still teaching. Earlier reels felt like being "talked at".
- A human, natural voice with a slightly professional delivery (chosen: Qwen3-TTS, voice A, round 2).
- Satisfying whooshes and dings from real recordings, never generic synthetic beeps.
- The earlier reels' math font: Computer Modern for equations and numbers, Avenir Next for words.

## Story shape

1. **Hook:** a true, surprising number before any rule. Nudge 2 by 0.01 and 2⁴ moves about 32 times as far, shown with bars at true scale.
2. **Reason, with numbers:** four equal tiles; one is nudged, three stay, so one nudge counts 2×2×2 = 8 times.
3. **Guess:** ask how many were nudged, then pause about 1.2 s with a visible countdown.
4. **Answer the hook:** 4 × 8 = 32.
5. **Honest limit:** leftover pieces vanish as the nudge shrinks.
6. **Rule as payoff:** the 4 comes down (four copies), the power drops to 3 (three left alone).
7. **Your turn:** a new input, a pause of about 1.8 s, then the worked answer.

Wording is short, spoken and concrete. No "position", "factor", "contribution" or "step term" in speech.

## Look

Background `#0c1c24` with a soft drifting glow; ink `#f8f2e4`; gold `#ffc04d` for the exponent and results; coral `#ff7d5c` for whatever is nudged; blue `#74c7f5` for what stays. Colour meaning never changes within a reel. Objects pop in with slight overshoot and move when they are spoken. Captions show two to five words with the current word in gold, and never leave a stray word that fits on the neighbouring card.

## Sound

Each sound lands on a visible motion, with the loudest point of the recording on the moment of impact. Effects sit about 17 dB under the voice overall and duck by up to 35% beneath speech. Notes stay in C major and climb as a product builds.
