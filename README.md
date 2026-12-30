<h1 align="center">Mark Up</h1>

<p align="center">
  <b>A notebook for the song you're listening to.</b><br>
  Mark Up follows Spotify on your Mac, shows the lyrics as they play, and lets you write all over them.<br>
  Made for rap, private to your Mac.
</p>

<p align="center">
  <a href="#set-it-up">Set it up</a> ·
  <a href="#what-it-does">What it does</a> ·
  <a href="#everyday-use">Everyday use</a> ·
  <a href="#if-something-goes-wrong">If something goes wrong</a> ·
  <a href="#your-privacy">Your privacy</a> ·
  <a href="#copyright-and-personal-use">Copyright</a> ·
  <a href="#how-far-to-trust-the-rhymes">How far to trust the rhymes</a> ·
  <a href="#sources">Sources</a>
</p>

> **A personal research project.** More than anything else, Mark Up is one person's study of how rap rhymes, and a tool for their own listening. It is free, non-commercial and not a product. It runs only on your own Mac. No song lyrics or recordings are in this repository, and lyrics belong to their writers and publishers. [Copyright and personal use](#copyright-and-personal-use)

<picture>
  <img alt="Mark Up following a song. Lyrics are on the left and notes on the right, with a bar between them. The line being heard is outlined, rhyming words share a colored bubble, and a strip at the top spells out the rhyme scheme." src="docs/images/hero.jpg">
</picture>

<p align="center"><sub>The song, lyrics and cover in these pictures were made up for this page.</sub></p>

## Set it up

You need a Mac, the [Spotify desktop app](https://www.spotify.com/download/mac/) and Python 3.10 or newer. There is nothing else to install.

**1. Check Python.** Open **Terminal** and run:

```bash
python3 --version
```

If it says 3.10 or higher, carry on. If it is older or missing, install the latest from [python.org](https://www.python.org/downloads/).

**2. Get Mark Up.** This makes a `mark-up` folder wherever Terminal is:

```bash
git clone https://github.com/cmehta413/mark-up.git
```

**3. Start it.**

```bash
cd mark-up
./start.command
```

Your browser opens **http://127.0.0.1:8765**. Leave the Terminal window open while you use it, and press `Control-C` there to stop.

**4. Let it see Spotify.** Play a song. The first time, macOS asks whether Terminal may control Spotify. Choose **Allow**. The song and its lyrics appear within a few seconds.

Next time, just double-click `start.command` in the `mark-up` folder.

<details>
<summary><b>Optional: browse your Spotify library too</b></summary>
<br>

Mark Up works without this. To open liked songs and playlists from inside it, you need Spotify Premium and a free developer app in your own Spotify account. Open **Library** in Mark Up and follow the steps there. No client secret is needed.

</details>

<details>
<summary><b>Update to the latest version</b></summary>
<br>

Stop Mark Up, then run this in the `mark-up` folder and start it again. Your notes stay as they are.

```bash
git pull
```

</details>

## What it does

The page has two halves: **Lyrics** on the left and **Notes** on the right. Drag the bar between them to give either one more room, or minimize the notes. Explanations and options wait behind **Settings**, so the lyrics are the first thing you see.

### Write on the lyrics

Click any line to scribble on it, and say whether the note is about meaning, rhyme, sound or a question. Highlight and underline words in colors that mean something to you: start from the named ones in **Settings**, rename them, and add up to five. The ink follows your cursor: drag slowly and it soaks in, quickly and it skips. **Highlights** lists everything you have marked in the song, with links back to each line. Notes sit beside the song, and you write them there too, so the lyrics stay in view.

<img alt="Writing a note beside the lyrics, with a choice of four pens: meaning, rhyme, sound and question." src="docs/images/notes.jpg">

On songs with several voices, name the performer where the voice changes. The name shows once, at the start of that line. You set it yourself, because neither Spotify nor the lyrics service says who performs which line.

### See how it rhymes

Words that rhyme share a color, including slant, internal and multisyllabic rhymes. The strip at the top spells out the scheme line by line as the song plays. **Rhyme stats** shows how dense the rhymes are and where they peak.

<img alt="Rhyme stats: rhyme density, end rhymes, internal rhymes per line, rhyme patterns and lengths, and a chart through the song." src="docs/images/stats.jpg">

It is a good guide, not the last word: most rhymes it colors are right, but it misses about 3 in 10. A dashed outline marks a **possible rhyme**, a close call to judge by ear. In **Settings** you can hide those, correct any word, pick an accent, and choose how strict it is: fewer but surer rhymes, or more of them with more mistakes. [How far to trust it](#how-far-to-trust-the-rhymes)

### Spot repetition, similes and ad-libs

Refrains, anaphora, alliteration, similes, ad-libs and more get a small sign beside the line. Point at one to see what it is. Both this and the rhymes are on at first; untick **Show wordplay** or **Show rhymes** to hide them.

<img alt="A small sign beside a lyric line, explained in a tooltip as a simile." src="docs/images/wordplay.jpg">

### Pair songs with film scenes

**Collections** put a lyric or a stretch of song next to a scene, for planning edits. Copy one as a code and send it to a friend, who can open it in their own Mark Up.

<img alt="A collection called Night drive edit, pairing two lyrics with film scenes and ideas." src="docs/images/collections.jpg">

## Everyday use

| To do this | Do this |
|---|---|
| Write on a line | Click it |
| See everything you highlighted | **Highlights** above the lyrics |
| Highlight, underline, change a rhyme color or pair with a scene | Select the words |
| Note several lines as they play | **Start a note**, then **Finish note** |
| Note a sound or a stretch of music | Drag across the timeline |
| Say who is performing | Select words in the line where the voice changes, then pick a name under **Performer**. It holds until the next name |
| Label a verse or chorus | Do the same, then tick **Section label** |
| Jump to a moment | Click any time, or the timeline |
| Write about the whole song | Use the box at the top of **Notes**; it saves as you type |
| Give the lyrics or notes more room | Drag the bar between them. Double-click it to reset, or drag it far right to minimize the notes |
| Hide or show the notes | **Minimize**, then **Show notes** |
| Change the accent, how strict it is, or your color names | **Settings** |
| Fix a word that is said differently | **Settings > Correct how a word sounds** |
| Share a collection | Open it, then **Share**. Friends add it with **Collections > Add a shared collection** |
| Find or export your notes | **All notes**, then search, or export to Markdown or JSON |

| Key | What it does |
|---|---|
| `Space` | Play or pause |
| `N` | Start or finish a note |
| `M` | Mark the line the keyboard is on |
| `Command-Return` | Save the note you are writing |
| `Esc` | Close what is open |
| `Left` and `Right` | Resize the notes, when the bar between the halves is selected |

## If something goes wrong

| What you see | What to do |
|---|---|
| "Mark Up needs Python 3.10 or newer" | Install it from [python.org](https://www.python.org/downloads/), then start Mark Up again. |
| "macOS blocked access" | Open **System Settings > Privacy & Security > Automation** and turn on **Spotify** under **Terminal**. |
| "Port 8765 is busy" | Mark Up is probably already running. Open http://127.0.0.1:8765. |
| "Mark Up has stopped" | The Terminal window was closed. Start it again. Notes you had saved are safe. |
| The page is waiting for a song | Play one in the Spotify app on this Mac. It can't follow your phone. |
| "No lyrics found" | Not every song has them. You can still annotate the sound, or press **Look for lyrics again**. |

## Your privacy

Your notes never leave your Mac unless you share a collection or export them. Everything is in the `data` folder, which git ignores.

- **Back up `data/notes.db`.** It is the only copy of your notes.
- **Never share the `data` folder.** It also holds saved lyrics and, if you connect your library, your Spotify sign-in.
- A shared collection includes its quoted lyrics and your ideas, but none of your other notes.

Two outside services are asked for information:

| Service | What it receives | What for |
|---|---|---|
| [LRCLIB](https://lrclib.net) | The song's title, artist, album and length | Lyrics |
| [MusicBrainz](https://musicbrainz.org) | The artist's name, while **Show rhymes** is on, as it is at first | Suggesting an accent from where they were born. It is never applied by itself, and each answer is kept for 90 days. |

Covers load from Spotify, as they do in the app. The optional library talks to Spotify directly.

## Copyright and personal use

Mark Up is first of all a personal research project: how well can a computer hear the rhymes in rap, and where does it fall short? The [method, scores and mistakes](#how-far-to-trust-the-rhymes) are all written up here. The app is for private listening, note-taking and study. It is not a product, a lyrics site or a service: nothing is hosted, sold or supported by ads.

- **Lyrics belong to their writers and publishers.** None are in this repository. The app looks up the song you are playing on LRCLIB and saves the lyrics on your Mac so you can write on them. LRCLIB's guide does not say its lyrics are licensed, and this project gives you no rights to them.
- **Music plays in your own Spotify app.** Mark Up does not record, copy or download it.
- **Please don't publish lyrics from it.** Keep them on your Mac, and quote only a line or two when you share a collection.
- **Not affiliated** with Spotify, LRCLIB, MusicBrainz, or any artist, label or publisher.
- **Something of yours here that shouldn't be?** [Open an issue](https://github.com/cmehta413/mark-up/issues) and it will be looked at promptly.

[What is in this repository, where it came from, and how the rhymes were learned](docs/copyright.md)

## How far to trust the rhymes

*Work in progress. Changes for better or worse are written down here.*

On artists it had not learned from, about **86% of the rhymes it colors** match a researcher's marks, and it **finds about 77%** of the rhymes that researcher marked. Researchers differ too: on eight verses marked by two of them, about 78% of one's rhymes matched the other's.

| 1.10.0, on 657 verses | Right: colored rhymes the researcher also marked | Found: the researcher's rhymes that were colored |
|---|---|---|
| All | 85.7% | 77.2% |
| At the ends of lines | 93.8% | 89.6% |
| Inside lines | 74.1% | 60.6% |

- **Trust line endings most.** Inside a line, about one colored rhyme in four is not one the researcher marked, though many of those are perfect rhymes they left out. About four in ten of theirs are missed.
- **Newer songs do worse inside lines.** On 1,051 songs marked by an AI, 1.9.0 found 68% of inside rhymes in songs from before 2008 and 57% from 2018 on. Line ends held steady. 1.10.0 narrows this but does not close it.
- **Part of what it learned from is AI-marked.** 1.10.0 also learned from 675 songs whose rhymes were marked by Claude, the AI that helped build this app, not by a researcher. The scores here still compare it only with researchers' marks. No AI runs in the app.
- **Why it misses rhymes.** A [study of its mistakes](docs/rhyme-weak-points.md) points mostly to things lyrics do not show: which syllables were stressed and how words were pronounced. Newer songs to learn from helped a little, and experts disagree on many of the same rhymes.

### How the model has improved

Only versions that changed how rhymes are found. All were run again on 30 Dec 2026, on the same 657 verses with the same counting rules.

| Version | What changed in the model | Right | Found | Line ends: right / found | Inside lines: right / found |
|---|---|---|---|---|---|
| 1.0.0 | Weighs several clues, not one rule at a time | 86.2% | 66.6% | 94.1% / 79.1% | 73.3% / 49.9% |
| 1.1.0 | Compares looser kinds of rhyme | 86.1% | 69.5% | 93.9% / 83.4% | 73.0% / 50.9% |
| 1.2.0 | Weighs different ways of saying a word | 86.2% | 70.6% | 93.8% / 84.5% | 73.3% / 51.9% |
| 1.3.0 | Uses small decision trees and more clues inside lines | 86.8% | 70.9% | 93.9% / 85.0% | 74.5% / 51.9% |
| 1.5.0 | Guesses which syllables are stressed or held | 87.1% | **71.5%** | **94.2%** / 85.6% | 74.9% / **52.7%** |
| 1.8.0 | Learns and grades the whole rhyme | **89.2%** | 70.8% | 93.7% / 86.9% | **80.4%** / 49.2% |
| 1.9.0 | Looks harder inside lines | 85.4% | 76.2% | 93.7% / 88.8% | 73.4% / 59.4% |
| **1.10.0** | Also learns from 675 AI-marked songs | 85.7% | **77.2%** | 93.8% / **89.6%** | 74.1% / **60.6%** |

- **Up to 1.5.0 it mostly found more. 1.8.0 mostly makes fewer mistakes,** and gives up some rhymes inside lines to do it. **1.9.0 goes the other way:** it finds many more inside lines, and more of what it colors there is wrong.
- **The gain holds on verses 1.0.0 never saw.** 1.3.0 and later were tested only on artists they had not learned from, but 1.0.0 to 1.2.0 had learned from some of these verses. On the 334 that 1.0.0 had not, right / found went from 86.7% / 66.5% in 1.0.0 to 89.2% / 70.8% in 1.8.0. 1.9.0 has not been scored on those alone.
- **Newer songs do not show the same gain in right.** On the 27 songs marked by an AI, right / found went 85.0% / 72.5%, 83.9% / 74.3%, 83.7% / 75.6%, 83.2% / 78.2%, 84.0% / 78.8%, 81.0% / 79.6% and 80.1% / 83.5%, in the same order. That is a small set, and its marks are not a researcher's.

### What changed in each version

Newest first. Click one to open it.

<details>
<summary><b>1.10.0</b> · 30 Dec 2026 · Learns from newer songs: finds more near rhymes</summary>
<br>

1.9.0 missed more rhymes in newer songs, nearly all of them near rhymes inside lines. The researchers' verses it learned from are mostly older, so it now also learns from 675 songs from 1990 to 2025. Claude, an AI, marked their rhymes before seeing the app's answers.

| Rhymes found, at the same share right as 1.9.0 | 1.9.0 | 1.10.0 |
|---|---|---|
| 375 AI-marked songs by other artists, inside lines | 62.4% | **66.4%** |
| The same songs, at the ends of lines | 88.9% | **90.4%** |
| 657 researchers' verses, inside lines | 59.7% | **61.0%** |
| The same verses, at the ends of lines | 89.1% | **90.0%** |

- **How sure it is.** Resampling puts the gain inside lines at 1.9 to 6.5 points on the 375 songs. On the researchers' verses it is 0.3 lower to 3.4 higher, so that gain could be chance.
- **It learned an AI's idea of a rhyme.** Against researchers, the AI's marks were 87% right and found 72% inside lines.
- **Near rhymes at line ends** such as "ride / rod" are now colored in any accent, not only shown as possible.
- **Shuffled words get a little more color:** 6.3 stretches per ten lines, up from 5.9.

[Details](docs/rhyme-weak-points.md#learning-from-newer-songs)

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.10.0)

</details>

<details>
<summary><b>1.9.0</b> · 30 Dec 2026 · Finds more inside lines: 59%, up from 49%</summary>
<br>

The app now looks harder for rhymes inside lines. They need less support than before, perfect rhymes close together need the least, and it learned which sounds tend to share a line from the same 5,047 unmarked songs. On artists it had not learned from:

| 657 verses | Right: 1.8.0 | Right: 1.9.0 | Found: 1.8.0 | Found: 1.9.0 |
|---|---|---|---|---|
| Fewer, surer rhymes | 91.6% | 88.3% | 65.9% | **72.0%** |
| Balanced | 89.2% | 85.4% | 70.8% | **76.2%** |
| More rhymes, less sure | 86.6% | 80.0% | 74.8% | **81.9%** |
| Balanced, at the ends of lines | 93.7% | 93.7% | 86.9% | **88.8%** |
| Balanced, inside lines | 80.4% | 73.4% | 49.2% | **59.4%** |

- **Inside lines this is mostly a trade:** more found, more wrong. The model itself improved mainly at line ends.
- **Many of the extra "mistakes" are fair.** About nine in ten inside colors are right if perfect rhymes the researcher left out also count, the same as before.
- **Shuffled words get more color:** 5.9 stretches per ten lines, up from 4.2, so more chance rhymes will show. "Fewer, surer rhymes" cuts them down.
- **The "Usually" ranges in the song stats were measured again.** They had been out of date since before 1.0.0.

[Details](docs/rhyme-weak-points.md#finding-more-inside-lines)

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.9.0)

</details>

<details>
<summary><b>1.8.2</b> · 30 Dec 2026 · A table of how the model has improved</summary>
<br>

Every version of the model was scored again the same way, for the [table above](#how-the-model-has-improved). The app has not changed, so the 1.8.0 scores still apply.

</details>

<details>
<summary><b>1.8.1</b> · 30 Dec 2026 · A shorter README</summary>
<br>

This page is shorter: what changed in each version, and how it was tested, now open when you click them. The app has not changed, so the 1.8.0 scores still apply.

</details>

<details>
<summary><b>1.8.0</b> · 30 Dec 2026 · Learns the whole rhyme: 89% right, up from 87%</summary>
<br>

What counts as a rhyme is now learned as a whole, in place of three separate corrections to hand-written rules. The app weighs every nearby pair of syllables twice, the second time knowing what rhymes around it, then grades each whole rhyme. It also learned which sounds tend to meet at line ends from 5,047 songs nobody had marked, an idea from [Reddy and Knight (2011)](#sources). On artists it had not learned from:

| 657 verses | Right: 1.7.0 | Right: 1.8.0 | Found: 1.7.0 | Found: 1.8.0 |
|---|---|---|---|---|
| Fewer, surer rhymes | 89.9% | **91.6%** | 67.0% | 65.9% |
| Balanced | 87.1% | **89.2%** | 71.5% | 70.8% |
| More rhymes, less sure | 83.8% | **86.6%** | 75.1% | 74.8% |
| Balanced, at the ends of lines | 94.2% | 93.7% | 85.6% | 86.9% |
| Balanced, inside lines | 74.9% | **80.4%** | 52.7% | 49.2% |

- **More of what it colors is right, mostly inside lines,** where it also finds fewer. The gain in right holds up when the verses are resampled (0.8 to 2.9 points). The drop in found may be chance (1.6 lower to 0.3 higher).
- **The 27 AI-marked songs disagree.** There, right fell from 84.0% to 81.0% and found rose from 78.8% to 79.6%. That could be chance (6.2 points lower to 0.4 higher), but it is a warning about newer songs.
- **It is slower:** about 0.6 seconds for an 80-line song, up from about 0.2.

[Details](docs/rhyme-weak-points.md#learning-the-whole-rhyme)

**Also new:** a highlight stays exactly as you drew it, and [a page on copyright](docs/copyright.md) says what is in this repository and where it came from.

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.8.0)

</details>

<details>
<summary><b>1.7.0</b> · 29 Dec 2026 · Highlighter ink and a table of highlights</summary>
<br>

- Highlights look like real highlighter ink and follow your cursor as you drag, so no two are the same.
- **Highlights**, above the lyrics, lists everything you have marked in the song.
- Labels are capitalized and every box has rounded corners.

How the app finds rhymes did not change, so the 1.5.0 scores still apply.

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.7.0)

</details>

<details>
<summary><b>1.6.0</b> · 29 Dec 2026 · A new look, performers and your own highlight colors</summary>
<br>

- A new look: tea green, with the lyrics on cream paper, and no separate dark mode.
- You can name who is performing from any line on.
- You can rename your highlight colors and have up to five. Purple replaced green.
- Rhymes and wordplay are on at first.

How the app finds rhymes did not change, so the 1.5.0 scores still apply.

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.6.0)

</details>

<details>
<summary><b>1.5.0</b> · 29 Dec 2026 · Guesses which syllables are stressed or held</summary>
<br>

The app also guesses the delivery from the words: which syllables are stressed, held or followed by a pause. The gain is small. On artists it had not learned from:

| How strict | Right: 1.4.0 | Right: 1.5.0 | Found: 1.4.0 | Found: 1.5.0 |
|---|---|---|---|---|
| Fewer, surer rhymes | 88.4% | 88.5% | 65.4% | 66.0% |
| Balanced | 85.5% | 85.6% | 69.9% | 70.4% |
| More rhymes, less sure | 81.9% | 82.5% | 73.5% | 74.0% |

[Details](docs/rhyme-weak-points.md#what-predicts-how-a-word-is-rapped)

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.5.0)

</details>

<details>
<summary><b>1.4.0</b> · 28 Dec 2026 · You choose how strict it is</summary>
<br>

You choose how strict the app is. On "Balanced", the default, it colors exactly what 1.3.0 did, so the 1.3.0 scores still apply. On artists it had not learned from:

| How strict | Right | Found |
|---|---|---|
| Fewer, surer rhymes | 88.4% | 65.4% |
| Balanced | 85.5% | 69.9% |
| More rhymes, less sure | 81.9% | 73.5% |

Most of the difference is inside lines. [Every version at each level](docs/rhyme-weak-points.md#how-strict-the-app-is-across-every-version)

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.4.0)

</details>

<details>
<summary><b>1.3.0</b> · 28 Dec 2026 · Better inside lines</summary>
<br>

Rhymes inside lines are judged with more to go on, such as how often a word is rhymed at all and whether nearby line endings share its sound. On artists it had not learned from, right inside lines rose from 70.5% to 72.1% and found from 50.3% to 51.1%. Counting possible rhymes, it now finds 60%. [Details](docs/rhyme-weak-points.md#rhymes-inside-lines)

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.3.0)

</details>

<details>
<summary><b>1.2.0</b> · 28 Dec 2026 · Weighs different ways of saying a word</summary>
<br>

The app weighs how likely each way of saying a word is, such as "ten" as "tin", from the pronunciations Condit-Schultz wrote down. On Ohriner's verses, whose pronunciations it did not learn from, rhymes found rose from 66.6% to 67.7%, with 81% right before and after. [Details](docs/rhyme-weak-points.md#how-likely-each-pronunciation-is)

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.2.0)

</details>

<details>
<summary><b>1.1.0</b> · 28 Dec 2026 · Finds looser rhymes, shows close calls as possible</summary>
<br>

Tracing each miss showed kinds of rhyme the app never compared, such as "house / out" at line ends and "matrix / naked". It now weighs them. On artists those weights had not learned from, rhymes found rose from 66% to 68%, with 85% right before and after. [Details](docs/rhyme-weak-points.md#learning-from-each-miss)

[Release notes](https://github.com/cmehta413/mark-up/releases/tag/v1.1.0)

</details>

<details>
<summary><b>1.0.0</b> · 28 Dec 2026 · Weighs several clues instead of one rule at a time</summary>
<br>

**The test used up to 1.0.0.** Music researcher Nathaniel Condit-Schultz marked the rhymes in 124 charting rap songs from 1979 to 2014 ([MCFlow](#sources)). Mark Up's rules were chosen on 59 of them and scored on the other 65.

| Version | Right: colored rhymes the researcher also marked | Found: the researcher's rhymes that were colored |
|---|---|---|
| Before testing on MCFlow | 89% | 55% |
| 27 Dec 2026: more rhymes inside lines | 88.3% | 61.4% |
| 27 Dec 2026: dense verses | 88.1% | 62.6% |
| 28 Dec 2026: fixes to words and endings | 88.0% | 62.4% |
| **1.0.0, 28 Dec 2026: weighs several clues** | **88.2%** | **66.5%** |

**Where 1.0.0 was strong and weak**

| 1.0.0 | Right | Found |
|---|---|---|
| At the ends of lines | 95% | 78% |
| Inside lines | 77% | 50% |

- **Trust line endings most.** Inside a line, about one colored rhyme in four is not one the researcher marked, and about half of theirs are missed.
- **Newer songs are harder.** It finds 77% of rhymes in songs from before 1993 and 60% in songs from 2004 to 2014.
- **What changed.** A rhyme inside a line used to pass or fail on one rule at a time. 1.0.0 weighed about 30 clues instead, and later versions weigh about 70, such as distance, matching consonants, pauses and nearby rhymes. How much each counts was learned from the two researchers' marks. Only those numbers are in this repository, no lyrics or marks.

</details>

### How it was tested

<details>
<summary><b>Every release side by side</b> · 1.0.0 to 1.5.0</summary>
<br>

All were run on the same material on 28 and 29 Dec 2026. Each cell shows right / found. These use an older count that marked spelled-out letters ("G", "T") as wrong, so they are about a point lower than [the table above](#how-the-model-has-improved). Compare them only with each other.

| Test | 1.0.0 | 1.1.0 | 1.2.0 | 1.3.0 | 1.3.0, unseen artists | 1.5.0, unseen artists |
|---|---|---|---|---|---|---|
| Ohriner's 265 verses | 81.3% / 63.6% | 81.1% / 66.6% | 81.1% / 67.7% | 82.9% / 69.3% | 81.8% / 68.2% | **81.9% / 68.3%** |
| Condit-Schultz's 124 songs | 87.8% / 67.2% | 87.9% / 70.0% | 88.1% / 71.1% | 89.5% / 72.6% | 88.6% / 71.2% | **88.7% / 72.2%** |
| Both, at the ends of lines | 93.7% / 77.9% | 93.4% / 82.2% | 93.4% / 83.4% | 93.5% / 84.5% | 93.4% / 83.8% | **93.8% / 84.4%** |
| Both, inside lines | 70.8% / 49.1% | 70.6% / 50.1% | 70.8% / 51.1% | 74.6% / 53.2% | 72.1% / 51.1% | **72.1% / 51.8%** |
| 27 songs marked by an AI | 85.0% / 72.5% | 83.9% / 74.3% | 83.7% / 75.6% | 83.2% / 78.2% | the same: never learned from | **84.0% / 78.8%** |
| Shuffled words colored (lower is better) | 6.1% | 6.3% | 6.4% | 6.3% | 6.6% | 6.5% |
| Scholars' examples of poetic devices found | 51 of 113 | 75 of 113 | 75 of 113 | 75 of 113 | the same | the same |

- **1.4.0 scores the same as 1.3.0** on its default setting, and 1.6.0 and 1.7.0 the same as 1.5.0, so they have no columns. 1.8.0 was scored later, beside 1.7.0, under [1.8.0](#what-changed-in-each-version).
- **Go by the "unseen artists" columns.** Every release learned from many of these verses, which flatters its scores, and those from 1.3.0 on learned the most from them. These columns score each artist with odds learned only from the others. For 1.1.0 and 1.2.0 the difference was under a point.
- **It finds more with each release.** Right held steady up to 1.2.0 and rose in 1.3.0, mostly inside lines.
- **On the 27 songs,** found is up 6.3 points since 1.0.0 and right is down 1.0. Inside lines both rose, from 73.3% / 64.2% to 76.1% / 72.0%. At line ends right fell from 92.2% to 88.7%, the result to watch. The cutoffs of 1.3.0 and 1.5.0 were chosen after seeing these songs.

</details>

<details>
<summary><b>Two researchers against each other</b></summary>
<br>

Eight verses were marked by both Ohriner and Condit-Schultz. With Condit-Schultz's marks as the answer key:

| 8 verses | Right | Found |
|---|---|---|
| Ohriner | 78% | 79% |
| Mark Up, before 1.0.0 | 81% | 47% |

So what the app colors holds up about as well as a second expert's marks, but it misses far more. Eight verses is a small sample.

</details>

<details>
<summary><b>A fresh test, by a second researcher</b> · 1.0.0 on 123 unseen verses</summary>
<br>

Mitchell Ohriner marked the rhymes in about 300 verses for the book [*Flow*](#sources). Songs used in any earlier test were left out and the counting rules were written down first. 1.0.0 learned from 142 of those verses. The other 123 stayed unopened until it was finished, and were then scored once:

| 123 unseen verses, 2,114 lines | Right: before | Right: 1.0.0 | Found: before | Found: 1.0.0 |
|---|---|---|---|---|
| All | 80% | **81%** | 59% | **64%** |
| At the ends of lines | 92% | 91% | 73% | 76% |
| Inside lines | 63% | 67% | 43% | 49% |

Resampling the verses gives a range of 79% to 84% right and 61% to 67% found for 1.0.0. 96 of the 123 verses are by the five artists Ohriner studied most.

</details>

<details>
<summary><b>27 newer and older songs, marked by an AI</b> · A weaker check, for styles the researchers' sets lack</summary>
<br>

These run from 1984 to today, and include drill, melodic rap and two UK artists, which the researchers' sets mostly lack. Nobody has published rhyme markings for them, so Claude, the AI that helped build this app, marked the rhymes in one verse of each before seeing the app's answers. That makes it a useful check but a weaker one than a researcher's. The songs were picked to cover eras and styles, not at random.

| 1.0.0, 28 Dec 2026 | Right | Found |
|---|---|---|
| 27 new songs, 374 lines | 85% | 73% |
| At the ends of lines | 92% | 78% |
| Inside lines | 73% | 64% |
| 9 of them from 2015 on | 80% | 67% |

The version before scored 86% and 69%, so here it finds more but is right slightly less often.

- **How reliable that marking is.** On six verses the researcher had already marked, Claude's marks agreed with 94% right and 86% found. Two careful readers differ, so 100% is not the target.
- **Where the app does worst.** On three dense Kendrick Lamar passages charted by Wadsworth and Needle ([2022](#sources)), only 72% was right and 31% found. They also count repeated phrases, alliteration and looser vowel matches, which the app leaves out, but it does miss a lot in verses like these.

</details>

<details>
<summary><b>Other checks</b> · An independent rescore, line breaks, poetic devices, other methods and possible rhymes</summary>
<br>

**An independent check.** A separate AI agent rescored 1.4.0 with its own code and confirmed the figures. It also found that "right" is a kind measure: a rhyme passes if it matches any one partner within three lines. Counting every linked pair, 77% are right. [What it found](docs/rhyme-weak-points.md#an-independent-check-of-the-scores)

**Real line breaks.** The lyrics the app reads are not always broken into lines where the researchers broke them. On 445 verses broken the way the app gets them, it did as well: 87.0% right and 72.2% found, from 86.7% and 71.4%. [Details](docs/rhyme-weak-points.md#do-the-apps-own-line-breaks-hurt)

**Poetic devices.** Repetition, alliteration and similes were checked against lines that scholars print as examples. The app now finds nearly all of their repetition, but only 9 of 38 alliterations, because looser rules mostly mark luck. [Scores and sources](docs/rap-reference.md#checked-against-scholars-examples)

**Compared with other methods.** Separate engines for each era did no better overall than one for all, and a rebuild of the best-known published method got far more wrong at the same reach. [Details](docs/rhyme-weak-points.md#would-another-engine-do-better)

**Possible rhymes.** Close calls get a dashed outline, about 2 for every ten lines on Balanced. They are not counted in the scores above, the rhyme scheme or the stats. With them included, the app finds about 67% of rhymes inside lines instead of 61%, on artists it had not learned from.

</details>

<details>
<summary><b>What the scores cannot tell you</b></summary>
<br>

- Each score compares with one reader's marks. Listeners can fairly disagree about a rhyme.
- The 65 songs have been scored more than once, so they are no longer a fresh test. Ohriner's verses are now used up too, so the next version will need new ones.
- Condit-Schultz's songs are chart hits from before 2015, and Ohriner's include few newer ones. Newer songs rest mostly on songs marked by an AI. Only the General American accent was scored.
- The app reads written lyrics. It cannot hear a word bent to fit, or where the beat falls.

The [reference](docs/rap-reference.md#scored-against-a-researchers-answer-key) has the counting rules, scores by era, and trials that did not help.

</details>

## Sources

Claims about rhyme, flow and pronunciation rest on peer-reviewed papers and two university press books. Each is listed with what it decided in the app.

**Rhyme and flow**

| Paper | What it shaped |
|---|---|
| Hirjee, H., & Brown, D. (2010). Using automated rhyme detection to characterize rhyming style in rap music. *Empirical Musicology Review*, 5(4), 121–145. [doi](https://doi.org/10.18061/1811/48548) | The kinds of rhyme the app looks for: slant, multisyllabic, mosaic, internal and link. How rhyme density is counted |
| Alim, H. S. (2003). On some serious next millennium rap ishhh: Pharoahe Monch, hip hop poetics, and the internal rhymes of *Internal Affairs*. *Journal of English Linguistics*, 31(1), 60–84. [doi](https://doi.org/10.1177/0075424202250619) ‡ | The terms chain, compound and bridge rhyme |
| Condit-Schultz, N. (2017). MCFlow: A digital corpus of rap transcriptions. *Empirical Musicology Review*, 11(2), 124–147. [doi](https://doi.org/10.18061/emr.v11i2.4961) § | The answer key the rhymes were scored against, and learned from |
| Katz, J. (2015). Hip-hop rhymes reiterate phonological typology. *Lingua*, 160, 54–73. [doi](https://doi.org/10.1016/j.lingua.2015.03.005) ‡ | Background on near rhymes in rap |
| Adams, K. (2009). On the metrical techniques of flow in rap music. *Music Theory Online*, 15(5). [doi](https://doi.org/10.30535/mto.15.5.1) | Counting lines and not bars, and the styles of flow, which Adams takes from A. Krims, *Rap Music and the Poetics of Identity* (Cambridge University Press, 2000) |
| Ohriner, M. (2019). *Flow: The Rhythmic Voice in Rap Music*. Oxford University Press. [doi](https://doi.org/10.1093/oso/9780190670412.001.0001) § | The fresh test, and marks to learn from, in the book's [data](https://github.com/mohriner/flowBook) |
| Reddy, S., & Knight, K. (2011). Unsupervised discovery of rhyme schemes. *Proceedings of the 49th Annual Meeting of the Association for Computational Linguistics: Human Language Technologies*, 77–82. [paper](https://aclanthology.org/P11-2014/) | Learning which sounds rhyme from lyrics nobody has marked |
| Wadsworth, B. K., & Needle, S. (2022). Rhyme, metrical tension, and formal ambiguity in Kendrick Lamar's flow. *Intégral*, 35. [article](https://theory.esm.rochester.edu/integral/35-2022/wadsworth-and-needle/) | Three charted passages used as a second answer key |
| Malmi, E., Takala, P., Toivonen, H., Raiko, T., & Gionis, A. (2016). DopeLearning: A computational approach to rap lyrics generation. *Proceedings of KDD '16*, 195–204. [doi](https://doi.org/10.1145/2939672.2939679) | A rival meaning of "rhyme density", noted so the two are not confused |

**Accents**

| Paper | What it shaped |
|---|---|
| Eberhardt, M., & Freeman, K. (2015). 'First things first, I'm the realest': Linguistic appropriation, white privilege, and the hip-hop persona of Iggy Azalea. *Journal of Sociolinguistics*, 19(3), 303–327. [doi](https://doi.org/10.1111/josl.12128) | Hip-hop's African American origins, and four sounds: "ride", "thing", dropped r and simplified endings |
| Blake, R., & Shousterman, C. (2010). Diachrony and AAE: St. Louis, hip-hop, and sound change outside of the mainstream. *Journal of English Linguistics*, 38(3), 230–247. [doi](https://doi.org/10.1177/0075424210374955) † | The St. Louis and Memphis setting |
| Becker, K. (2014a). (r) we there yet? The change to rhoticity in New York City English. *Language Variation and Change*, 26(2), 141–168. [doi](https://doi.org/10.1017/S0954394514000064) † | Dropped r in the New York setting |
| Becker, K. (2014b). The social motivations of reversal: Raised BOUGHT in New York City English. *Language in Society*, 43(4), 395–420. [doi](https://doi.org/10.1017/S0047404514000372) † | Keeping "caught" and "cot" apart in the New York setting |
| Eberhardt, M. (2008). The low-back merger in the Steel City: African American English in Pittsburgh. *American Speech*, 83(3), 284–311. [doi](https://doi.org/10.1215/00031283-2008-021) † | How far "caught" and "cot" have merged in African American English |
| Hall-Lew, L. (2013). 'Flip-flop' and mergers-in-progress. *English Language and Linguistics*, 17(2), 359–390. [doi](https://doi.org/10.1017/S1360674313000063) † | The same merger in San Francisco |
| Anderson, B. L. (2002). Dialect leveling and /ai/ monophthongization among African American Detroiters. *Journal of Sociolinguistics*, 6(1), 86–98. [doi](https://doi.org/10.1111/1467-9481.00178) † | When "ride" becomes one vowel |

**Repetition and ad-libs**

| Paper | What it shaped |
|---|---|
| Dubremetz, M., & Nivre, J. (2018). Rhetorical figure detection: Chiasmus, epanaphora, epiphora. *Frontiers in Digital Humanities*, 5, 10. [doi](https://doi.org/10.3389/fdigh.2018.00010) | Finding repeated openings and endings, and why many repeats mean nothing |
| Wallmark, Z. (2022). Analyzing vocables in rap: A case study of Megan Thee Stallion. *Music Theory Online*, 28(2). [doi](https://doi.org/10.30535/mto.28.2.10) | What an ad-lib is |

**Definitions and test lines for repetition, alliteration and similes**

Scholars' handbooks and reference works, not peer-reviewed papers. [How the app scores on their examples](docs/rap-reference.md#checked-against-scholars-examples).

| Work | What it shaped |
|---|---|
| Bullinger, E. W. (1898). *Figures of Speech Used in the Bible*. Eyre & Spottiswoode. [scan](https://archive.org/details/figuresofspeechu00bull) | Anaphora, epistrophe, anadiplosis, epizeuxis and simile |
| Burton, G. O. *Silva Rhetoricae*. Brigham Young University. [site](http://rhetoric.byu.edu) | Short definitions and examples of the same devices |
| Corson, H. (1892). *A Primer of English Verse*. Ginn. [scan](https://archive.org/details/primerofenglishv00corsuoft) | Lines from Shakespeare and Tennyson marked for alliteration |
| Gummere, F. B. (1885). *A Handbook of Poetics*. Ginn. [scan of the 1913 printing](https://archive.org/details/ahandbookpoetic04gummgoog) | Alliteration going by the stressed syllable, and what is not a simile |
| Wilstach, F. J. (1924). *A Dictionary of Similes* (rev. ed.). Grosset & Dunlap. [scan](https://archive.org/details/dictionaryofsimi0000fran) | How similes are worded |

† Only the abstract was read. ‡ Not read directly: Alim is used as described by Hirjee and Brown, and Katz as described by later work. § The data was used; the paper or book was not read. Neither [MCFlow](https://github.com/Computational-Cognitive-Musicology-Lab/MCFlow) nor Ohriner's data states a licence, so none of their lyrics or marks are in this repository. It does hold numbers worked out from them: [how often some words were said each way](dictionary/spoken.txt), and the [learned odds](dictionary/odds.json.gz). The rest were read in full or in the parts relied on.

**Not backed by a paper yet**

- "Pin" and "pen" sounding alike, and "bird" keeping its r in New York.
- The table of rap styles in the reference, which is general knowledge.
- This project's own choices: calling two syllables a multisyllabic rhyme, giving rhymes inside a line their own scheme letters, and how far apart repeated words may be and still count.
- The "usual" ranges in Rhyme stats, the scores above and the accent trial, which were measured here.

**Data the app runs on.** The [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict) (Carnegie Mellon University, included under its [licence](dictionary/LICENSE)) says how each word sounds, in General American. Counts of how rappers said some words come from Condit-Schultz's [MCFlow](#sources). Lyrics come from LRCLIB and birthplaces from MusicBrainz.

## More

- [Rhyme and rap reference](docs/rap-reference.md): the terms, accents and measurements behind the rhyme features
- [Copyright and personal use](docs/copyright.md): what is in this repository and where it came from
- [Design notes](docs/design.md) and [credits](docs/credits.md)

To run the tests:

```bash
PYTHONPATH=. python3 -m unittest discover -s tests
```
