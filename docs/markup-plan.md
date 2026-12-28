# Mark Up build plan

Design: `features-design.md`. Standard library Python 3.10+, plain JS, no dependencies. CSP is `default-src 'self'`: no inline scripts or style attributes; data goes in with textContent. Errors are JSON `{error}` with a non-2xx status. Non-GET requests send `Content-Type: application/json`.

| Piece | Files |
|---|---|
| Rhyme engine | `rhymes.py`, `tests/test_rhymes.py` |
| Collections panel | `static/collections.js`, `static/collections.css` |
| Storage, routes, page | `store.py`, `server.py`, `static/app.js`, `static/index.html`, `static/style.css`, their tests |

## Rhyme engine
`analyse(lines, accent="standard", corrections=None) -> {"spans": [...], "guessed": [...], "unknown": [...]}`
- `lines`: list of str, one per lyric line; blank lines stay so indexes match.
- `accent`: `standard`, `southern`, `new_york`, `st_louis`. Unknown value: ValueError.
- `corrections`: `{word: sounds_like}`, lower-case; `sounds_like` is one or more ordinary words.
- span: `{"line": int, "start": int, "end": int, "group": int, "sure": bool, "why": str}`, character offsets into the original line, not overlapping within a line, sorted. `group` starts at 0 in order of appearance, sure rhymes first. `sure` is false for possible rhymes, and `why` says which kind: `close` for a close call, `accent` for one that only works under another accent.
- `guessed`: words pronounced by rule or spelling; `unknown`: words left out. Lower-case, unique, in order.
- `can_say(text) -> bool`: every word in `text` has a pronunciation.
- `ACCENTS`: dict of accent id to label.

## Collections routes
- `GET /api/collections` -> `[{id, name, count}]`, most recently changed first
- `POST /api/collections {name}` -> 201 `{id, name, count}`; `PUT /api/collections/ID {name}`; `DELETE /api/collections/ID`
- `GET /api/collections/ID` -> `{id, name, pairings: [PAIRING]}`; `PUT /api/collections/ID/order {ids}`
- `POST /api/collections/ID/pairings` -> 201 PAIRING; `PUT /api/pairings/ID`, `DELETE /api/pairings/ID`
- `GET /api/collections/ID/export` downloads Markdown
- PAIRING: `{id, uri, name, artist, album, artwork, duration_ms, start_ms, end_ms, line_text, film, scene, film_time, link, idea}`. Writable: `uri, start_ms, end_ms, line_text` (creation only) and `film, scene, film_time, link, idea`. `film` or `scene` or `idea` is required. `link` must be http(s). Text fields are strings, empty when unset; `end_ms`, `start_ms` may be null.

`collections.js` exports `initCollections({ root, playAt })` returning `{ show(), add(moment) }`.
- `moment`: `{uri, name, artist, start_ms, end_ms, line_text}`; `add` opens a new-pairing form for it.
- `playAt(pairing)`: the page plays that moment.
