# Spot Notes

A private page on your Mac for annotating whatever Spotify is playing: single lyric lines, moments, stretches of sound, and labelled sections.

## Run it

Needs macOS, the Spotify desktop app and Python 3.10 or newer. There is nothing to install.

```bash
python3 server.py
```

Or double-click `start.command`. It opens http://127.0.0.1:8765. The first time, macOS may ask to let it control Spotify; allow it.

## Use it

- Click a lyric line to write a note on it.
- **Note this moment** (`N`) annotates the sound right now.
- **Mark start** / **Mark end** (`[` and `]`), or dragging across the timeline, annotates a stretch. Tick **Section label** for verse, chorus and so on.
- Click any time to jump Spotify there. `Space` plays and pauses.
- **All notes** searches every note and exports to Markdown or JSON.

## Optional: your library

Liked songs and playlists need a free developer app in your own Spotify account, and that account needs Premium. Open **Library** and follow the steps. No client secret is needed.

## Good to know

- It follows the Spotify app on this Mac, not your phone.
- Lyrics come from [LRCLIB](https://lrclib.net), which receives each song's title, artist, album and length. Some songs won't have any.
- Notes and sign-in details stay in `data/`, which git ignores. Back up `data/notes.db` to keep your notes safe.

## Tests

```bash
PYTHONPATH=. python3 -m unittest discover -s tests
```
