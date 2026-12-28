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
  <a href="#how-far-to-trust-the-rhymes">How far to trust the rhymes</a> ·
  <a href="#sources">Sources</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/hero-dark.jpg">
  <img alt="Mark Up following a song. The line being heard is outlined, rhyming words share a colored bubble, a strip at the top spells out the rhyme scheme, and notes are taped in the margin." src="docs/images/hero.jpg">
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

This repository is private, so GitHub will only let you in with an account that has access.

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

### Write on the lyrics

Click any line to scribble on it, and say whether the note is about meaning, rhyme, sound or a question. Highlight and underline words in colors you name yourself. Notes sit in the margin beside the song.

<img alt="Writing a note on a lyric line, with a choice of four pens: meaning, rhyme, sound and question." src="docs/images/notes.jpg">

### See how it rhymes

Turn on **Show rhymes** and words that rhyme share a color, including slant, internal and multisyllabic rhymes. The strip at the top spells out the scheme line by line as the song plays. **Rhyme stats** shows how dense the rhymes are and where they peak.

<img alt="Rhyme stats: rhyme density, end rhymes, internal rhymes per line, rhyme patterns and lengths, and a chart through the song." src="docs/images/stats.jpg">

It is a good guide, not the last word: most rhymes it colors are right, but it misses more than a third. You can correct any word or color, and pick an accent. [How far to trust it](#how-far-to-trust-the-rhymes)

### Spot repetition and wordplay

Refrains, anaphora, alliteration, similes, ad-libs and more get a small sign beside the line. Point at one to see what it is.

<img alt="A small sign beside a lyric line, explained in a tooltip as a simile." src="docs/images/wordplay.jpg">

### Pair songs with film scenes

**Collections** put a lyric or a stretch of song next to a scene, for planning edits. Copy one as a code and send it to a friend, who can open it in their own Mark Up.

<img alt="A collection called Night drive edit, pairing two lyrics with film scenes and ideas." src="docs/images/collections.jpg">

## Everyday use

| To do this | Do this |
|---|---|
| Write on a line | Click it |
| Highlight, underline, change a rhyme color or pair with a scene | Select the words |
| Note several lines as they play | **Start a note**, then **Finish note** |
| Note a sound or a stretch of music | Drag across the timeline |
| Label a verse or chorus | Do the same, then tick **Section label** |
| Jump to a moment | Click any time, or the timeline |
| Write about the whole song | Use the **Song note** box; it saves as you type |
| Fix a word that is said differently | **Show rhymes**, then **Correct how a word sounds** |
| Share a collection | Open it, then **Share**. Friends add it with **Collections > Add a shared collection** |
| Find or export your notes | **All notes**, then search, or export to Markdown or JSON |

| Key | What it does |
|---|---|
| `Space` | Play or pause |
| `N` | Start or finish a note |
| `M` | Mark the line the keyboard is on |
| `Command-Return` | Save the note you are writing |
| `Esc` | Close what is open |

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
| [MusicBrainz](https://musicbrainz.org) | The artist's name, only with **Show rhymes** on | Suggesting an accent from where they were born. It is never applied by itself, and each answer is kept for 90 days. |

Covers load from Spotify, as they do in the app. The optional library talks to Spotify directly.

## How far to trust the rhymes

*Work in progress. Every version is scored the same way, so changes for better or worse show up here.*

**The test.** Music researcher Nathaniel Condit-Schultz marked the rhymes in 124 charting rap songs from 1979 to 2014 ([MCFlow](#sources)). Mark Up's rules were chosen on 59 of them and scored on the other 65.

| Version | Right: colored rhymes the researcher also marked | Found: the researcher's rhymes that were colored |
|---|---|---|
| Before testing on MCFlow | 89% | 55% |
| 27 Dec 2026: more rhymes inside lines | 88.3% | 61.4% |
| 27 Dec 2026: dense verses | 88.1% | 62.6% |
| **28 Dec 2026: current** | **88.0%** | **62.4%** |

**Where it is strong and weak**

| Current version | Right | Found |
|---|---|---|
| At the ends of lines | 96% | 76% |
| Inside lines | 74% | 44% |

- **Trust line endings most.** Inside a line, about one colored rhyme in four is not one the researcher marked, and more than half of theirs are missed.
- **Newer songs are harder.** It finds 74% of rhymes in songs from before 1993 and 55% in songs from 2004 to 2014.

**What the scores cannot tell you**

- They compare with one researcher's reading. Listeners can fairly disagree about a rhyme.
- The 65 songs have been scored more than once, so they are no longer a fresh test. A new one is under way.
- Nothing after 2014 is covered, nor any song outside the charts, and only the General American accent was scored.
- The app reads written lyrics. It cannot hear a word bent to fit, or where the beat falls.

The [reference](docs/rap-reference.md#scored-against-a-researchers-answer-key) has the counting rules, scores by era, and trials that did not help.

## Sources

The rhyme features follow published research where it exists. Each source is listed with what it decided in the app.

**Research**

| Source | What it shaped |
|---|---|
| Hirjee, H., & Brown, D. (2010). Using automated rhyme detection to characterize rhyming style in rap music. *Empirical Musicology Review*, 5(4), 121–145. [doi:10.18061/1811/48548](https://doi.org/10.18061/1811/48548) | The kinds of rhyme the app looks for: slant, multisyllabic, mosaic, internal, and rhymes that link lines. Also rhyme density: rhyming syllables divided by all syllables |
| Alim, H. S. (2003). On some serious next millennium rap ishhh: Pharoahe Monch, hip hop poetics, and the internal rhymes of *Internal Affairs*. *Journal of English Linguistics*, 31(1), 60–84. [doi:10.1177/0075424202250619](https://doi.org/10.1177/0075424202250619) | The terms chain, compound and bridge rhyme, as described by Hirjee and Brown |
| Condit-Schultz, N. (2017). MCFlow: A digital corpus of rap transcriptions. *Empirical Musicology Review*, 11(2), 124–147. [doi:10.18061/emr.v11i2.4961](https://doi.org/10.18061/emr.v11i2.4961) | The answer key the rhymes were scored against. The [corpus](https://github.com/Computational-Cognitive-Musicology-Lab/MCFlow) states no licence, so none of it is in this repository |
| Adams, K. (2009). On the metrical techniques of flow in rap music. *Music Theory Online*, 15(5). [doi:10.30535/mto.15.5.1](https://doi.org/10.30535/mto.15.5.1) | Counting lines and not bars, because phrases often run over the bar line |
| Krims, A. (2000). *Rap Music and the Poetics of Identity*. Cambridge University Press. Read through: Walker, J. (2001). Review. *Music Theory Online*, 7(4). [doi:10.30535/mto.7.4.2](https://doi.org/10.30535/mto.7.4.2) | The scholarly names for rap genres and styles of flow, in the [reference](docs/rap-reference.md) |
| Malmi, E., Takala, P., Toivonen, H., Raiko, T., & Gionis, A. (2016). DopeLearning: A computational approach to rap lyrics generation. *Proceedings of KDD '16*, 195–204. [doi:10.1145/2939672.2939679](https://doi.org/10.1145/2939672.2939679) | A rival meaning of "rhyme density", noted so the two are not confused |

**Data and reference works**

| Source | What it shaped |
|---|---|
| Carnegie Mellon University. [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict). Included under its [licence](dictionary/LICENSE) | How each word is said, in General American |
| RapPad. [Introducing Blueprints](https://www.rappad.co/blueprints/faq) | A second, public tool that counts rhyme density the same way |
| Academy of American Poets. [Rondeau](https://poets.org/glossary/rondeau) | R as the sign for a refrain |
| Wikipedia. [African-American Vernacular English](https://en.wikipedia.org/wiki/African-American_Vernacular_English), [New York City English](https://en.wikipedia.org/wiki/New_York_City_English), [Cot–caught merger](https://en.wikipedia.org/wiki/Cot%E2%80%93caught_merger), [Vowel changes before historic /r/](https://en.wikipedia.org/wiki/English-language_vowel_changes_before_historic_/r/) | The accent settings. These are general references, not research papers |
| Wikipedia. [List of hip-hop genres](https://en.wikipedia.org/wiki/List_of_hip-hop_genres) | A check on the list of styles in the reference |

**What is this project's own.** The "usual" ranges in Rhyme stats, the scores and the accent trial are measurements made here, not published results. So are the choices to call two syllables a multisyllabic rhyme and to give rhymes inside a line their own scheme letters. The [reference](docs/rap-reference.md) gives the methods and limits, including where the app does poorly.

## More

- [Rhyme and rap reference](docs/rap-reference.md): the terms, accents and measurements behind the rhyme features
- [Design notes](docs/design.md) and [credits](docs/credits.md)

To run the tests:

```bash
PYTHONPATH=. python3 -m unittest discover -s tests
```
