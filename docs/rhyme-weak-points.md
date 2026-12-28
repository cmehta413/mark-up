# Where the rhyme colors fall short, and why

Checked on 28 December 2026 with version 1.0.0. This is every expert-marked English rap verse found so far: 124 songs marked by Nathaniel Condit-Schultz ([MCFlow](https://doi.org/10.18061/emr.v11i2.4961)) and 290 verses marked by Mitchell Ohriner (for [*Flow*](https://doi.org/10.1093/oso/9780190670412.001.0001)). The breakdowns use 265 of Ohriner's verses. The other 25, from songs looked at during earlier checks, were scored on their own: 82% right and 62% found. About half of the rest helped the app learn, so this is a study of its mistakes, not a fresh test. The [README](../README.md#how-far-to-trust-the-rhymes) has the fair scores.

## The weak point

The app finds about 8 in 10 rhymes at the ends of lines, but only about half of those inside lines. Inside lines hold 43% of the marked rhymes and 64% of the misses.

What the missed rhymes sound like in the dictionary, compared with their closest partner:

| Missed rhymes | Inside lines | Line ends |
|---|---|---|
| Same vowels, close consonants ("flow / throw") | 39% | 18% |
| Different vowels ("feeling / building") | 25% | 44% |
| Same vowels, partly alike consonants | 18% | 10% |
| Same vowels, different consonants | 16% | 24% |
| The same word again | 4% | 4% |

## Possible reasons, tested

| Idea | Verdict | Evidence |
|---|---|---|
| It needs more songs to learn from | **No** | It finds about as many inside rhymes in verses it learned from (49%) as in ones it did not (49% and 52%). |
| Dense verses confuse it | **No** | It finds 44% to 52% inside lines at nearly every density. |
| Partners are too far apart | **No** | Only 3% of missed inside rhymes have their nearest partner more than one line away. |
| The accent setting is wrong | **Barely** | Even the best setting for each artist, picked with the answers in hand, finds 1 point more. |
| Written words hide how a line was rapped | **Yes, the main one** | When two similar sounds were both stressed in the performance, 58% were marked as rhymes. When they were not, 7% were. |
| The dictionary differs from what was said | **Yes** | Half of the marked pairs with different dictionary vowels were rapped with the same vowel. Common cases: "go / for", "feeling / building", and short "e" against short "i". |
| Experts disagree | **Yes** | On eight verses marked by both, 34 of the 77 inside rhymes the app missed were not marked by the second expert either. |
| Researchers accept looser rhymes | **Partly** | The app rarely links the same vowel with different consonants, since those meet by chance so often. |
| Small words are ignored | **Partly** | Rhymes made only of words like "it" and "you" are found 10% of the time, and are 12% of the inside misses. |

**How much would hearing the song help?** MCFlow records how each syllable was pronounced, stressed and timed. A simple model was trained to pick rhymes inside lines from the text alone, then with that information added, always tested on songs it had not seen. Each was held to 70% right:

| What the model knows | Inside rhymes found |
|---|---|
| Text only | 49% |
| Text and beat | 51% |
| Text, performed stress and vowels | 59% |
| All of it | 61% |

So the voice matters much more than the beat. The app, which also uses groups of rhymes, finds 54% of the same pairs at 73% right. It is probably close to what lyrics alone allow.

## Limits of this study

- One researcher marked the stress, the vowels and the rhymes in MCFlow. Hearing a rhyme may have shaped how the rest was written down, which would make the voice look more useful than it is.
- The comparison of experts rests on eight verses.
- Few verses are from after 2014, and few are by women.

## What to try next

1. **Show likely rhymes as "possible". Done after 1.0.0.** Pairs with odds of 30% to 45% now get a dashed outline. Across all these verses that adds 1,649 possible rhymes, 1.5 for every ten lines, and 39% of them are right. Shuffled lyrics produce about as many (1.7), so a possible rhyme is a reason to listen, not evidence of one. A lower cutoff added more but was right less often.
2. **Allow rapped vowels word by word,** such as short "e" with short "i" when the consonants match, instead of one accent for a whole song.
3. **Find newer marked verses.** Ben Duinker's [2020 dissertation](https://doi.org/10.82308/5425) covers 472 verses from 160 songs, rhyme included. No download of the marks was found, so they would have to be requested.
