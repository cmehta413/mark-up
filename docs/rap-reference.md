# American rap: styles, rhyme schemes and accents

A working reference for rhyme highlighting. Styles and accent notes are compiled from general knowledge, with [Wikipedia's genre list](https://en.wikipedia.org/wiki/List_of_hip-hop_genres) as the index to check against. Styles overlap, and new ones keep appearing.

## Styles by region and era

| Region | 1980s | 1990s | 2000s | 2010s on |
|---|---|---|---|---|
| New York | Old school, golden age, early hardcore | Boom bap, hardcore, mafioso, jazz rap, horrorcore, conscious | Mixtape and street rap, chipmunk soul, underground | Brooklyn and Bronx drill, revivalist boom bap, cloud rap |
| Philadelphia, New Jersey, New England | Early gangsta | Live-band and jazz rap, hardcore | Street rap | Jersey club rap, Philadelphia trap |
| Virginia, DC, Maryland | Go-go rap | Futuristic party rap | Minimal coke rap | DMV flow |
| Los Angeles | Electro, gangsta | G-funk, gangsta, alternative and freestyle scenes | Jerkin' | Ratchet, new West Coast, jazz-influenced |
| Bay Area | Mobb beginnings | Mobb music, underground collectives | Hyphy | Post-hyphy, SoundCloud-era styles |
| Atlanta | Bass | Dungeon Family soul, bass | Crunk, snap, trap | Melodic and "mumble" trap, plugg, rage |
| Memphis, Nashville | | Memphis horrorcore, early crunk, pimp rap | Crunk, buck | Memphis trap revival |
| Houston, Texas | Early gangsta | Country rap, chopped and screwed | Houston mainstream wave | Psychedelic trap |
| New Orleans, Louisiana | | Bounce, No Limit and Cash Money street rap | Punchline mixtape rap, Baton Rouge street rap | Melodic pain rap |
| Miami, Florida | Miami bass | Bass, street rap | Hustler rap | SoundCloud rap, Florida drill |
| Chicago | | Conscious and soulful, fast chopper | Chipmunk soul, chopper | Drill, bop |
| Detroit | | Horrorcore, battle rap, soulful underground | Battle rap, soulful underground | Off-beat Detroit street rap |
| Cleveland, Kansas City, St. Louis, Minneapolis | | Melodic chopper, horrorcore | Melodic St. Louis pop rap, chopper, indie | Chopper, indie |

## Rhyme patterns

**Where rhymes sit across lines**
- **Couplets (AABB):** pairs of lines.
- **Monorhyme run (AAAA):** one sound held for three or more lines.
- **Alternating (ABAB)** and **ballad (ABCB).**
- **Enclosed (ABBA).**
- **Chain:** a sound that keeps returning while new ones enter.
- **Scheme switch:** one sound is dropped for another partway through a verse.

**Where rhymes sit within lines**
- **End:** last word to last word.
- **Internal:** inside one line.
- **Link:** the end of one line to the start or middle of the next.
- **Bridge:** middle of one line to middle of another.
- **Compound:** two overlapping internal pairs in one line.

**How the sounds match**
- **Perfect:** same vowel and ending.
- **Slant:** same vowel, similar ending.
- **Assonance / consonance:** vowels only / consonants only.
- **Multisyllabic:** two or more syllables in a row.
- **Mosaic:** one word against several.
- **Bent:** a word pronounced unusually to fit.
- **Holorime:** nearly the whole line.
- **Identical / homophone:** same word or same sound. The app does not count repeated words.

The link, bridge, compound, chain and multisyllabic categories follow [Hirjee and Brown's rap rhyme research](https://kb.osu.edu/server/api/core/bitstreams/faf8d6c6-59e3-5470-9f3e-5025dbcf637e/content).

## Accent features that can create or break a rhyme

| Feature | Often heard in | Effect |
|---|---|---|
| "i" flattened to "ah" | South | "ride" moves toward "rod" |
| "pin" and "pen" merged | South, and widely in African American English | "ten" matches "tin" |
| "-ing" as "-ang" | South, West Coast | "thing" matches "bang" |
| r dropped after a vowel | New York, parts of the South | "door" matches "go" |
| "here", "there" as "hurr", "thurr" | St. Louis | both match "her" |
| Final t, d or l softened | Widespread | "cold" moves toward "coat" |
| "caught" and "cot" merged | Much of the West | "dawn" matches "don" |

## Trial: 45 songs, mostly 1990s and 2000s

Line endings linked to a rhyme within two lines, against the same endings shuffled. This checks line endings only.

| Accent rules | Change in rhymes above chance | Songs better / worse |
|---|---|---|
| Standard | baseline (33 points above chance) | |
| Caught = cot | +0.4 | 9 / 1 |
| Pin = pen | +0.3 | 6 / 2 |
| Southern bundle | +0.2 overall, +0.6 in the South | 8 / 9 |
| Dropped r | -0.3 overall, +0.6 in New York | 10 / 17 |
| Here = hurr | 0.0 | 1 / 2 |
| Dropped final t, d, l | -0.6 | 3 / 14 |
| **Best rules chosen by region, on unseen songs** | **0.0** | **7 / 7** |
| Accent chosen by neighbouring lines | +0.4 beyond caught = cot | 17 / 19 |

| | Songs | Lines in couplets | Lines in runs of 3+ |
|---|---|---|---|
| New York | 12 | 36% | 15% |
| West | 7 | 33% | 14% |
| South | 13 | 24% | 22% |
| Midwest | 6 | 19% | 21% |
| St. Louis | 4 | 26% | 26% |
| Philadelphia, New Jersey | 3 | 32% | 25% |

**Limits:** small regional groups; lyrics are typed by volunteers in mostly standard spelling; no one has checked links by ear; only rules on top of one dictionary were compared, not separate pronunciation engines.

### Typical rhyme stats

The middle half of the same 45 songs, counted by `rhyme_stats.py`. The app shows these as "Usually". Measure them again if the matching rules in `rhymes.py` change.

| | Lower quarter | Middle | Upper quarter |
|---|---|---|---|
| Syllables that rhyme | 12% | 16% | 20% |
| Bars that end on a rhyme | 46% | 56% | 69% |
| Rhymes inside each bar | 0.19 | 0.23 | 0.35 |
