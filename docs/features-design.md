# Markup, collections and rhymes: design (draft, not yet approved)

**Why:** plan music edits that pair song moments with film scenes, and study lyrics closely.

## Approved by request
- Highlight and underline lyrics in several colours.
- A general note about the whole song.
- Collections of edit ideas. Film scenes are not played or synced inside a note.
- Rhyme highlighting is a toggle, **off by default**.

## Proposed behaviour
- **Markup:** select words, then pick highlight or underline and one of five colours. Clicking a line without selecting still opens a note. Each colour can be given a meaning, such as "imagery".
- **Song note:** one box above the lyrics.
- **Collections:** a collection is a named, ordered list of pairings, from one song or many. A pairing is a lyric line or stretch of song, a film, a scene description, and an optional film time, link and idea. Clicking the song side plays that moment.
- **Rhymes:** with the toggle on, syllables that sound alike share a colour. It never alters the user's own markup.
- **Pronunciation:** the user can correct a word by giving a word it sounds like, for one song, one artist or everywhere.

## Rhyme approaches
1. **Pronunciation dictionary plus user corrections (recommended):** offline, no audio needed, imperfect on slang until corrected.
2. Listen to the vocals: isolate them and recognise sounds. Needs an audio file the user owns; large models; weak on dense rap.
3. Ask an AI model to mark rhymes: handles slang better, but sends lyrics out, costs money and varies between runs.

**Non-goals:** storing or playing film clips, exporting finished video, capturing Spotify's audio.

## Evidence for approach 1 (trial on four songs)
| Song | Words in the dictionary | Line endings with a nearby same-vowel rhyme | Exact rhymes only |
|---|---|---|---|
| Karma Police | 99% | 52% | 0% |
| Lose Yourself | 99% | 74% | 24% |
| Bad and Boujee | 94% | 28% | 0% |
| Last Last | 78% | 26% | 13% |

Match on vowel sounds, not exact rhymes. Slang and other languages need corrections. These figures count matches; nobody has judged whether each one is a real rhyme.
