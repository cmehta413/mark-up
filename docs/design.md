# Mark Up: design and plan

**Intent:** annotate lyrics and stretches of sound in whatever Spotify is playing, privately, on one Mac.

## Behaviour (approved)
- The page follows the song playing in the Mac Spotify app.
- Click a lyric line to annotate it; mark a start and end to annotate the sound; label sections (intro, verse...).
- Notes light up as the song reaches them. Clicking a time jumps Spotify there.
- Notes are saved locally, keyed by Spotify URI, searchable and exportable (JSON, Markdown).
- Songs without lyrics still get the timeline.
- Library browsing (liked songs, playlists) is optional and needs the user's own Spotify developer app.

**Non-goals:** hosting, multiple users, phone playback, waveforms (Spotify does not supply audio).

## Approaches
1. **Local page + Mac Spotify app scripting (picked):** no developer account for the core; only follows this Mac.
2. Spotify Web API for everything: follows any device, but needs Premium, a developer app and constant polling.
3. Spicetify/Chrome extension: lives inside Spotify, but breaks when Spotify updates.

## Look
From the Claude Design canvas: paper, pencil, kraft and tape, with four pens for notes. Departures: album art replaces the
sketch and, like the Spotify logo, stays straight and uncovered (Spotify's rules); song titles keep their own capitals;
the note form is docked at the bottom because real songs are long; the dark version is derived.
Fonts, one per job: Bradley Hand for headings, Shantell Sans (bundled) for what you write, American Typewriter for lyrics (Special Elite
if installed), and the system font for controls, times and hints. Nine fonts were compared on the note cards; Bradley Hand was the
hardest to read small. The lyric sheet is ruled, with a red margin line.

## Builder's calls
- Python standard library only, SQLite, plain JS. Server on `127.0.0.1:8765` only.
- Rejects foreign Host/Origin headers so other websites cannot read notes or drive Spotify.
- Lyrics come from LRCLIB, which receives title, artist, album and duration. Results are cached.
- Spotify sign-in uses PKCE, so no client secret is stored.

## Plan
| Part | File | Proven by |
|---|---|---|
| Player | `spotify_local.py`: `now()`, `control(action, ...)` | live check |
| Lyrics | `lyrics.py`: `parse_lrc(text)`, `fetch(song)` | `tests/test_lyrics.py` |
| Notes | `store.py`: `Store(path)` | `tests/test_store.py` |
| Library | `spotify_library.py`: `Library(path)` | `tests/test_library.py` (simulated Spotify) |
| HTTP | `server.py` | `tests/test_server.py` |
| Page | `static/` | live browser check |

## Review focus
1. The song changes mid-note: the draft stays with the original song.
2. Lyrics service is down: say so, don't record the song as having no lyrics.
3. Ads, podcasts or Spotify closed: a clear state, no crash.
4. Note text containing HTML is shown as text.
5. Untimed lyrics can still be annotated.
