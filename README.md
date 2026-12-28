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
  <a href="#your-privacy">Your privacy</a>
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

It is a good guide, not the last word. Checked against a researcher's markings of 65 songs, 88% of the rhymes it colors are right, and it finds 62% of them. You can correct any word or color, and pick an accent. [How it was measured](docs/rap-reference.md#scored-against-a-researchers-answer-key)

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

## More

- [Rhyme and rap reference](docs/rap-reference.md): the terms, accents and measurements behind the rhyme features
- [Design notes](docs/design.md) and [credits](docs/credits.md)
- Rhymes use the [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict), included under its [licence](dictionary/LICENSE)

To run the tests:

```bash
PYTHONPATH=. python3 -m unittest discover -s tests
```
