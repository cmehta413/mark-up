# Mark Up

A private page on your Mac for annotating whatever Spotify is playing: single lyric lines, moments, stretches of sound, and labelled sections.

## Run it

Needs macOS, the Spotify desktop app and Python 3.10 or newer. There is nothing to install.

```bash
python3 server.py
```

Or double-click `start.command`. It opens http://127.0.0.1:8765. The first time, macOS may ask to let it control Spotify; allow it.

## Use it

- **Write on a line:** click it.
- **Highlight, underline or pair with a scene:** select words with the mouse, or focus a line and press `M`. **Name your highlight colors** names each color.
- **Note several lines:** press **Start a note** (`N`). The line playing now is highlighted, then each new one, until you press **Finish note**. In a part with no lyrics it notes that stretch of sound. You can also drag across the timeline. Tick **Section label** for verse, chorus and so on. Click a line while gathering to end the note there. **Edit** lets you correct the times of a sound note or section.
- **Song note:** the box above the lyrics saves as you type.
- **Collections:** ordered lists that pair a lyric or stretch of song with a film scene, for planning edits. Film scenes are described or linked, never played here.
- **Pens:** each note is about meaning, rhyme, sound or a question. The pen shows on the lyric line, and **In the margins** can show one pen at a time.
- **Share a collection:** open it and press **Share**. The code is copied for you to paste to a friend, who adds it with **Collections > Add a shared collection**. You can also save it as a file. Codes carry a version number: newer versions of Mark Up always open older codes. The code includes the quoted lyrics and your ideas, but no other notes.
- **Show rhymes:** off until you switch it on. It is tuned for rap. If a word is said differently, correct how it sounds for the song, the artist or everywhere, or pick an accent. Select words to change or remove a rhyme color. Point at a colored word to light up everything it rhymes with.
- **Show repetition and wordplay:** marks repeated lines, anaphora, epistrophe and other repetition, alliteration, similes and ad-libs, with a key you can switch on and off by kind. Each gets a small sign beside the line; point at the sign or the words to see what it is. Metaphor and double meanings depend on meaning, so those are for your notes.
- **Rhyme scheme:** with **Show rhymes** on, the strip at the top shows the scheme around the line playing, one box a line, with a letter for every rhyme in the line (ABBA; x is an ending with no rhyme nearby), and names the end-rhyme pattern. Letters start again with each passage. Click one to hear that line.
- **Rhyme stats:** rhyme density, end-rhyme patterns (couplets, monorhyme, alternate), internal and multisyllabic rhymes, and where rhymes are densest. Counted from the written lyrics, so treat the numbers as a good estimate.
- Click any time to jump Spotify there. `Space` plays and pauses.
- **All notes** searches every note and exports notes and markup to Markdown or JSON.

## Optional: your library

Liked songs and playlists need a free developer app in your own Spotify account, and that account needs Premium. Open **Library** and follow the steps. No client secret is needed.

## Good to know

- It follows the Spotify app on this Mac, not your phone.
- Lyrics come from [LRCLIB](https://lrclib.net), which receives each song's title, artist, album and length. Some songs won't have any.
- With **Show rhymes** on, [MusicBrainz](https://musicbrainz.org) receives the artist's name, to suggest an accent from where they were born. It is never applied by itself, and the answer is kept so each artist is asked about once.
- Notes and sign-in details stay in `data/`, which git ignores. Back up `data/notes.db` to keep them safe.
- `data/` also holds cached lyrics and your Spotify sign-in. Never share or commit it.
- Rhymes use the [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict), included under its [licence](dictionary/LICENSE).

## Tests

```bash
PYTHONPATH=. python3 -m unittest discover -s tests
```
