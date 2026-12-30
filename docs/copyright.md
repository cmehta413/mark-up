# Copyright and personal use

Mark Up is, more than anything else, a personal research project. It studies how rap rhymes and how well a computer can find those rhymes, and it is a tool for one person to listen and take notes on their own Mac. It is independent and non-commercial, and not tied to any university or company. What was tried, what worked and what did not is in [the study of its mistakes](rhyme-weak-points.md). This page says plainly what is in the repository, where it came from, and what is not settled. It is not legal advice, and a notice like this does not give anyone permission to use lyrics.

## What the app does with songs

| | What happens | Where it stays |
|---|---|---|
| Music | Plays in your own Spotify app. Mark Up reads which song is playing and where it is up to. | It never touches the recording |
| Lyrics | Looked up on [LRCLIB](https://lrclib.net) for the song you are playing | The `data` folder on your Mac, which git ignores |
| Covers | Shown from Spotify | Not saved in this repository |
| Your notes | Written by you | The `data` folder |
| Shared collections | Hold your ideas and the lyrics you quoted | Wherever you send them, so quote only a line or two |

## What is in this repository

| Part | From | Terms |
|---|---|---|
| Code, documents and pictures | This project. The song, lyrics and cover in the pictures were made up. | No licence is given, so ordinary copyright applies |
| `dictionary/cmudict.gz` | CMU Pronouncing Dictionary | [Its licence](../dictionary/LICENSE) |
| `dictionary/spoken.txt` | Counts of how often some words were said each way, worked out from Condit-Schultz's MCFlow | MCFlow states no licence |
| `dictionary/odds.json.gz` | Numbers learned from the sources below | See below |
| `static/fonts/` | Shantell Sans | [SIL Open Font License](../static/fonts/LICENSE.txt) |
| Spotify logos | [Spotify's design guidelines](https://developer.spotify.com/documentation/design) | They belong to Spotify AB |
| Lines in the tests | Made up, or the examples scholars print for poetic devices, mostly from the Bible, Shakespeare and Tennyson | Sources are listed in `tests/scholars.py` |

There are no song lyrics, recordings, album covers or researchers' marks in it.

## How the rhymes were learned

The rhyme engine learned from two researchers' marked verses (Condit-Schultz's MCFlow and the data behind Ohriner's *Flow*) and from the lyrics of 5,047 songs on LRCLIB. The next version also learned from one verse each of 675 songs, with lyrics from LRCLIB and rhymes marked by Claude, an AI. The songs were under copyright. They were read privately, to count things and weigh clues: how often a word is rhymed, which sounds meet at the ends of lines, and which share a line.

What was kept is numbers, sounds and single words. There are no lines or phrases, and no song can be put back together from them.

## What is not settled

- **Learning from lyrics.** Whether this kind of use is allowed can depend on the case and the country. Being non-commercial helps in the United States but [does not settle it](https://www.copyright.gov/fair-use/).
- **The researchers' data.** Neither set states a licence. Both are [credited](../README.md#sources), and only numbers worked out from them are here.
- **Lyrics from LRCLIB.** Its guide does not say they are licensed. Anyone wanting to run something like this for the public would need licensed lyrics.

## How it is kept this way

- `data/`, which holds saved lyrics and notes, is ignored by git.
- `tests/test_repository.py` fails if saved lyrics, a database, music or an unexpected kind of file is about to be added, or if the learned file holds anything longer than a single word.
- On 30 Dec 2026, every version of every text file here was compared with about 5,500 real songs. No run of six words matched, apart from counting ("one two three") and "New York New York".

## Asking for a change

If something here is yours and should not be, please [open an issue](https://github.com/cmehta413/mark-up/issues).
