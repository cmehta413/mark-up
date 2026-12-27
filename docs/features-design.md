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

## Rap comes first
Rhyme detection is designed for and tested on rap. Trial on ten songs, each compared with the same words shuffled, to show what chance alone produces:

| Song | Words known, before and after slang rules | Line endings linked (shuffled) | All stressed syllables linked (shuffled) | Matches of 3+ syllables (shuffled) |
|---|---|---|---|---|
| MF DOOM, Figaro | 95% to 98% | 83% (49%) | 68% (43%) | 22 (3) |
| Eminem, Lose Yourself | 98% to 99% | 69% (41%) | 55% (44%) | 35 (8) |
| Nas, N.Y. State of Mind | 95% to 98% | 84% (46%) | 47% (43%) | 8 (7) |
| Biggie, Juicy | 96% to 99% | 51% (29%) | 37% (28%) | 4 (4) |
| Kendrick Lamar, DNA. | 95% to 99% | 52% (37%) | 47% (36%) | 20 (8) |
| Migos, Bad and Boujee | 91% to 97% | 55% (45%) | 41% (42%) | 30 (11) |
| Future, Mask Off | 89% to 94% | 19% (30%) | 26% (29%) | 2 (2) |
| Westside Gunn, DON PISTOLA | 94% to 97% | 72% (39%) | 46% (41%) | 12 (7) |
| Outkast, Rosa Parks | 96% to 98% | 74% (44%) | 46% (44%) | 12 (12) |
| Dave, Location | 96% to 97% | 49% (25%) | 29% (26%) | 5 (2) |

What this decides:
- Colour line endings and multi-syllable matches. Lone internal matches are close to chance, so show them only when the same sound repeats nearby.
- Match vowels first, with loosely similar consonants. Join words, so a phrase can rhyme with a phrase.
- Ship a rap slang list and rules for dropped g's, "-er" to "-a" and joined words.
- Repetition is not rhyme. Hooks and ad-libs (Mask Off) will show few links.
- Mark guessed pronunciations, and let the user correct words and remove or add links by hand.

These numbers count links; nobody has yet judged each one by ear. The build should be checked against a few verses the user has marked up.

## Accents and genre
Trial details are in [rap-reference.md](rap-reference.md).
- Choosing rules by region gave no gain on unseen songs, so genre does not pick the rules automatically.
- One default for every song: standard American pronunciation, "caught" and "cot" merged, and the slang list.
- An accent menu (Southern, New York, St. Louis) per artist or song, for when the ear disagrees.
- Corrections are remembered per artist, so results improve with use. Accent depends more on the performer than the genre.
- Links that only work with a different accent are offered as "possible", not coloured as certain.
- Revisit automatic choice once there are user-corrected verses to test against.
