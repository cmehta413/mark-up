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
2. **Allow rapped vowels word by word. Partly done after 1.0.0.** Short "e" now rhymes with short "i" ("pen / pin"), and short "i" with "ee" ("building / feeling"), when both words end neighboring lines on the same or a very close sound. That adds 56 rhymes across these verses, and 54 are right. Inside lines, experts accept such pairs only about one time in five, so there they are left out.
3. **Find newer marked verses.** Ben Duinker's [2020 dissertation](https://doi.org/10.82308/5425) covers 472 verses from 160 songs, rhyme included. No download of the marks was found, so they would have to be requested.

## Would another engine do better?

Tested on 28 December 2026. Mark Up's engine is its own: only the pronunciation dictionary comes from outside. Each method below was tested on artists it had not learned from.

| Method | Right | Found |
|---|---|---|
| Mark Up, relearned for this test | 83.5% | 66.5% |
| [Hirjee and Brown (2010)](https://doi.org/10.18061/1811/48548), at the setting that finds most | 42% | 78% |
| The same, at a middle setting | 47% | 72% |
| The same, at a strict setting | 69% | 35% |

Hirjee and Brown's method was rebuilt from the tables and description in their paper. It is not their program, and theirs may do better.

**Changes to Mark Up's engine that were tried**

| Idea | Result |
|---|---|
| A separate engine for each era | Worse at picking rhymes to add in all three eras. At dropping doubtful ones, slightly better before 1993 and worse after. Each era alone probably has too few songs to learn from. |
| A different setting for each artist's accent | 1 point more found at best, even when picked with the answers in hand. |
| A more complex learning method (boosted trees) | Almost no difference with the clues of 1.0.0. With the newer clues it helps, and is [now used](#rhymes-inside-lines). |
| Relearning from every marked verse | Finds 1 point more, but colors more shuffled lyrics by luck (6.8% of words, up from 6.2%). Not used. |
| Adapting to how the lines around it rhyme | Helped 1979 to 1986 songs (81% to 83% right), but colored still more shuffled lyrics (7.5%). Not used. |
| Hirjee and Brown's sound tables inside this engine | A fifth of a point more right. Not worth the extra tables. |
| Near vowels at line ends | 54 of 56 added rhymes right, no more luck than before. **Used.** |

**A reader rather than a formula.** In an earlier check on six verses, Claude read the lyrics and marked the rhymes itself. It scored 94% right and 86% found, against 91% and 71% for the app at that time on the same verses. It is the most promising alternative seen so far. It would mean sending lyrics to an outside service, it may already know some songs, and six verses is a small sample.

## Learning from each miss

Every missed rhyme in the 657 marked verses was traced to the step that lost it. The biggest groups:

| Why it was missed | Line ends | Inside lines |
|---|---|---|
| Never compared: the vowels match, but the rhyme sits inside a longer word or closes on other sounds ("house / out", "matrix / naked") | 27% | 19% |
| Compared, but judged too unlikely | 16% | 41% |
| The dictionary gives different vowels | 24% | 14% |
| Treated as an unstressed syllable | 18% | 15% |
| Everything else | 15% | 11% |

The first and fourth groups were blind spots: those pairs were never weighed at all. Some are usually real. When two neighboring lines end on whole words with the same vowel but different closing sounds, experts marked 84% of the pairs the app had skipped. Inside a line, two syllables within longer words that close on the same sounds were real half the time.

**The fix.** A new step weighs these pairs by about 45 clues and links only those with odds of at least 60%. For this test it was scored on artists its weights had not learned from:

| 657 verses | Right: before | Right: now | Found: before | Found: now |
|---|---|---|---|---|
| All | 84.9% | 84.7% | 65.9% | **68.4%** |
| At the ends of lines | 93.7% | 93.4% | 78.4% | **82.1%** |
| Inside lines | 70.8% | 70.5% | 49.1% | 50.0% |

- **On 25 verses no weights learned from,** found rose from 62.1% to 64.8% and right moved from 82.0% to 81.8%. Resampling gives a gain in found of 1 to 4 points. The verses had been scored once before, and some may be songs the other researcher marked, so this is not a fully fresh test.
- **On the 27 AI-marked songs,** found rose from 72.5% to 74.3% and right fell from 85.0% to 83.9%.
- **The cost.** Shuffled lyrics, where rhymes are luck, get 6.5% of words colored, up from 6.2%.
- **What is left.** Most of the gain is at line ends. The largest remaining group is inside lines, where the app did compare the pair and the clues pointed the wrong way.

## Does spelling cause misses?

*Measured 28 Dec 2026, released in 1.2.0.*

**Unusual spellings cause few misses.** The table covers rhymes at line ends in both researchers' songs.

| How the word is spelled | Share of rhymes | Found |
|---|---|---|
| As in a dictionary | 92% | 85% |
| A rap spelling the app has listed ("wit", "thang") | 5% | 75% |
| Unlisted, so guessed from its letters | 2% | 48% |

Having the app say up to 7,000 words another way ("-ing" as "-in'", "-er" as "-a") moved rhymes found by less than half a point.

**Words that sound alike are treated alike.** The app compares sounds, so "soul" and "sole" rhyme with the same words. A double meaning written either way does not change that.

**The lyrics source matters little.** The app reads LRCLIB's text, not the researchers'. For 49 of Condit-Schultz's songs, both texts were scored on the words they share: 83% right and 69% found with the researcher's, 84% and 70% with LRCLIB's. The difference is within chance. The other 75 songs had no match or could not be looked up.

**Ordinary spellings can hide how a word was said.** Condit-Schultz also wrote down how each word sounded. Of 504 missed rhymes on ordinary words whose dictionary vowels never matched, 143 did match in those notes, such as "forget" with "hit". The next section covers what the app does about it.

## How likely each pronunciation is

*Added 28 Dec 2026, released in 1.2.0.*

Text cannot say how a word was rapped, so the app now weighs the possibilities:

- **How often each version was heard.** "Forget" was heard as "fuh-get" 9 times and "fuh-git" 5. The counts for 535 word sounds are in [spoken.txt](../dictionary/spoken.txt).
- **How often its sound changes, for words with little or no record.** An "e" before "n", as in "ten", was said as "i" 11% of the time, so "tent" gets those odds too. Small words are left out of this step, since "and" is often "in".
- **What that does to a rhyme.** Two words that usually share a vowel count fully. Two that share one only in a rarer pronunciation need more support. This applies to rhymes inside lines and to those the clues decide. Clear matches at line ends are not weighed down.
- **What overrides it:** a correction made for the song, or an accent that changes the vowel.

It replaces a first version that listed 22 words and treated both ways of saying them as equal.

| Test | 1.1.0 | 22 words (never released) | 1.2.0 |
|---|---|---|---|
| Ohriner's 265 verses, right | 81.1% | 81.0% | 81.1% |
| Ohriner's 265 verses, found | 66.6% | 66.9% | **67.7%** |
| Condit-Schultz's 124 songs, right | 87.9% | 87.8% | 88.1% |
| Condit-Schultz's 124 songs, found | 70.0% | 70.3% | **70.8%** |
| 27 newer songs marked by an AI, right | 83.9% | 83.9% | 83.8% |
| 27 newer songs marked by an AI, found | 74.3% | 75.4% | 75.6% |

- **None of the pronunciations came from Ohriner's data.** For Condit-Schultz's songs, the odds were learned from half the artists and scored on the other half. The 22 words had seen all of them, so that comparison favors the older version.
- **Against the 22 words,** 48 of Ohriner's verses improved and 11 got worse. With 95% confidence, rhymes found rose by 0.5 to 1.1 points there and 0.3 to 0.9 on Condit-Schultz's songs. Right did not fall on either: the change is within chance on Ohriner's verses and 0.0 to 0.6 points up on Condit-Schultz's songs.
- **At line ends, right slipped** from 91.3% to 91.0% on Ohriner's verses while found rose from 81.2% to 82.0%.
- **Ohriner's verses were scored three times:** an early version let "and" set the odds for "candy", and another misread "im", written for "him", as "I'm". Both were found by a test or by reading the learned list, not from Ohriner's scores, which moved by 0.1 points or less.
- **In shuffled words,** where any color is chance, 6.4% were colored, up from 6.3%.

**Tried and dropped: letting each song adjust the odds.** If a rapper rhymed "pen" with "win", "ten" became more likely to be "tin" in the same song. It did not help, with one verse or the whole song as evidence. Rhymes alone say too little: "pen / win" fits either word changing.

**Limits.** The counts are one researcher's hearing of 124 chart songs, and only stressed syllables are covered.

## Rhymes inside lines

*Added 28 Dec 2026, released in 1.3.0.*

Version 1.2.0 missed 3,466 of the 7,209 rhymes experts marked inside lines. Why:

| Why it was missed | Share |
|---|---|
| Compared, but judged too unlikely | 42% |
| Never compared: stops inside a longer word | 19% |
| Treated as an unstressed syllable | 15% |
| The dictionary gives different vowels | 13% |
| Everything else | 11% |

**Experts do not agree on these either.** On the eight verses both researchers marked, Ohriner's marks include 69% of Condit-Schultz's rhymes inside lines, and 75% of Ohriner's match. The app found 40% there, with 82% right.

**What was added.** Most misses were a matter of judgment, so the app got more to judge by:

- **How often a word is rhymed at all.** Inside lines, "because" almost never is, and "flame" often is. This covers 2,494 words.
- **Whether the sound matches nearby line endings,** and how common that vowel is in those lines.
- **Whether the syllables on either side line up too,** and whether both sit at the same place in their lines.
- **How well it fits the rhyme it would join.**

The clues are now weighed by small decision trees, 100 for each of three steps, instead of one weight per clue. They are in [odds.json.gz](../dictionary/odds.json.gz): numbers and single words, no lyrics.

**Result, on artists it had not learned from.** Version 1.2.0 was relearned the same way for a fair comparison. Each cell shows right / found.

| 657 verses | 1.2.0, relearned | 1.3.0 |
|---|---|---|
| Inside lines | 70.5% / 50.3% | **72.1% / 51.1%** |
| At the ends of lines | 93.3% / 82.8% | 93.4% / 83.8% |
| All | 84.8% / 68.9% | 85.5% / 69.9% |
| Inside lines, found with possible rhymes counted | not measured | 60.3% |

| 27 newer songs marked by an AI | 1.2.0 | 1.3.0 |
|---|---|---|
| Inside lines | 73.5% / 65.8% | **75.6% / 70.5%** |
| At the ends of lines | 89.7% / 81.9% | 87.8% / 83.2% |
| All | 83.7% / 75.6% | 83.2% / 78.2% |

- **More of the gain is in being right than in finding more.** With 95% confidence, right inside lines rose by 0.6 to 2.4 points and found by 0.0 to 1.7.
- **Against 1.2.0 as released,** which had already learned from these verses, found inside lines is level at 51.1% and right is 1.3 points higher.
- **Possible rhymes improved more.** Counting the dashed ones, it finds 60% inside lines, up from 57% for 1.2.0 as released. There are more of them: 2.1 for every ten lines, up from 1.4. About 42% are right, up from 40%.
- **The cutoffs were chosen after seeing both sets.** A looser first choice did well on the researchers' verses but cost 2 points of right on the 27 songs. So the 27 songs are no longer a fully fresh test.
- **The cost.** Shuffled lyrics get 6.6% of words colored, as before. A typical song takes about 0.2 seconds instead of 0.13.

**Tried and dropped:** checking whether related pairs back each other up (if A fits B and B fits C, A may fit C). It added almost nothing.

**What is left.** About half the rhymes inside lines are still missed. Experts themselves share only about 7 in 10, so the realistic room is roughly 20 points, and much of it depends on how the words were performed.

## The search for more marked rap

Searched on 28 December 2026. Most published expert markings are already used here.

**One more expert source.** Jonah Katz posted [rhyme data for seven songs](http://hdl.handle.net/1811/81125) alongside a [2017 commentary](https://doi.org/10.18061/emr.v12i1-2.5926). It has 852 entries giving the sounds that rhyme, not full lyrics, so it cannot score whole verses. It can check the sound rules. None of it was used to build the engine. The article could not be opened, so the layout was worked out from the file: a blank distance was read as the start of a new set of rhymes.

| 536 neighboring rhymes | Line ends (114) | Elsewhere (422) |
|---|---|---|
| Same vowel, same closing sounds | 64% | 42% |
| Same vowel, close or partly alike | 28% | 35% |
| Same vowel, different closing sounds | 5% | 21% |
| Different vowels | 3% | 3% |

- **It supports weighing rhymes that close on other sounds,** mostly inside lines, where they are one in five.
- **It supports the short "i" and "ee" rule.** That pair makes up 10 of the 15 rhymes with different vowels.
- **It shows how much the vowel matters:** 97% of these rhymes share one, against 10% of random pairs from the same song.

**Expert sources that offer no usable marks:** Hirjee's 2010 thesis tested five hand-marked songs but does not include the marks, and the theses by Waller and Oddekalv were not found to offer a data file. Waller's could not be opened.

**Fan markings.** The YouTube channel [Spited](https://www.youtube.com/@Spited) has about 500 videos with rhymes colored syllable by syllable. By title, 14 are songs the two researchers also marked, two of them ("Lose Yourself" and "The Way I Am") marked by both. Those shared songs can show how far fan markings agree with experts before any are relied on. This has not been measured yet.

**Not used:** RhymeMap's answer key, because an AI marked it, and it covers line ends only.

### A second search

*Also 28 December 2026, after 1.3.0. The engine has learned nothing from these.*

| Source | What it offers | Use |
|---|---|---|
| [Regional Hip Hop](https://github.com/Computational-Cognitive-Musicology-Lab/Regional_Hip_Hop), from the lab behind MCFlow | 50 songs from five cities with stress and rhythm marked. Only one, "Bad and Boujee" (2016), has its rhymes filled in | One song to test on. The stress marks could be useful later |
| [Oddekalv's 2022 thesis](https://www.uio.no/ritmo/english/people/postdoctoral-fellows/kjellaod/oddekalv-what-makes-the-shit-dope.pdf), University of Oslo | Short excerpts with chosen rhymes marked. Four checked here are of songs not in the other sets | Tests what is found, not what is right, as not every rhyme is marked |
| [Bansal and others (2025)](https://arxiv.org/abs/2505.00035) | Mentions 200 hand-marked verses | None. No download was found, it does not say who marked them, and it is a preprint |
| Theses by Waller and Duinker | Could not be opened | Duinker's 472 verses are still the best lead, by asking the author |

**How each release does on them:**

| | 1.0.0 | 1.1.0 | 1.2.0 | 1.3.0 |
|---|---|---|---|---|
| "Bad and Boujee", right | 23 of 26 | 24 of 29 | 28 of 33 | 30 of 34 |
| "Bad and Boujee", found | 22 of 40 | 23 of 40 | 31 of 40 | 32 of 40 |
| Four thesis excerpts, found | 45 of 75 | 46 of 75 | 48 of 75 | 48 of 75 |

This is far too little to measure a release by, but it points the same way as the larger tests. The song's marks were probably made by a student in the lab, and the excerpts were copied from the thesis's pictures by an AI.

## What predicts how a verse rhymes?

*Added 28 Dec 2026. Nothing here is in the app yet.*

Tested on the 124 MCFlow songs, which come with a year, a tempo and the beat each syllable falls on. Regions were assigned by hand from where the artists are from.

| | 1979–86 | 1987–92 | 1993–96 | 1997–2003 | 2004–14 |
|---|---|---|---|---|---|
| Syllables that rhyme | 14% | 18% | 24% | 28% | 24% |
| Rhymes that sit inside lines | 19% | 27% | 44% | 45% | 40% |
| Rhymes of two or more syllables | 21% | 32% | 41% | 52% | 57% |
| Lines in plain couplets | 70% | 68% | 59% | 36% | 36% |

- **Era is the strongest predictor.** The rise in rhyme and the longer chains agree with what [Condit-Schultz (2017)](https://doi.org/10.18061/emr.v11i2.4961) reports from the same songs.
- **Beat matters too.** At line ends, about 91% of stressed syllables on beat 4 rhyme, against 61% on beat 1. Inside lines the range is 7% to 36%.
- **Longer lines hold more inside rhymes,** in any era.
- **Tempo says little.** Slower songs have somewhat more rhymes inside lines, but most tempo differences disappear once the year is held fixed.
- **Region shows no clear difference** once the year is held fixed and artists, not songs, are compared. With 124 songs, a small one could be missed. [Gilbers and others (2020)](https://doi.org/10.1177/0023830919881479) did find East and West Coast rap to differ, but in rhythm and melody.
- **Genre was not tested,** as the songs carry no subgenre labels.

**Would knowing them help the app?** The step that adds rhymes inside lines was relearned with each clue and tested on artists it had not seen. The score is average precision, where 1 is perfect.

| Added clue | Score | Change (95% range) |
|---|---|---|
| None | 0.597 | |
| Tempo | 0.593 | -0.018 to +0.006 |
| Region | 0.594 | -0.021 to +0.009 |
| **Year** | **0.636** | **+0.004 to +0.063** |
| Year and beat | 0.641 | +0.011 to +0.070 |

- **Year looked worth trying,** and years shuffled between songs gave no gain. But this tested one step, learned from MCFlow alone. The full test is below.
- **Beat adds little beyond year,** and the app has no beat information to use.

**The full test: the year does not beat 1.3.0, so it was left out.** All three steps were relearned from both researchers' verses with the year added, then the whole app was scored on artists it had not learned from. Each cell shows right / found.

| 657 verses | 1.3.0 | With the year | With shuffled years |
|---|---|---|---|
| Inside lines | 72.1% / 51.1% | 72.0% / 51.0% | 72.2% / 50.7% |
| All | 85.5% / 69.9% | 85.5% / 69.7% | 85.5% / 69.7% |

- **No cutoff changed that.** A looser one found 0.3 points more and was right 0.4 points less often. A stricter one did the reverse.
- **On the 27 songs marked by an AI** it was mixed: 83.1% / 78.6%, against 83.2% / 78.2%. The nine songs since 2015 improved from 81.3% to 86.0% right, and the 18 older ones fell from 84.0% to 82.0%. That is too few songs to act on.
- **Why the first test misled.** With both researchers' verses to learn from, the same step scores 0.619 on MCFlow without the year and 0.627 with it. The year mostly says that older songs rhyme less inside lines. It does not help tell a real pair from a chance one within an era.
- **Where the years came from.** MCFlow gives its own. For the second researcher's 265 verses, 84 came from the data and 181 were filled in from memory by an AI, so some may be off by a year or two.

### Should newer and older songs be treated differently?

*Also 28 Dec 2026. Tested because the newer songs above seemed to gain from the year. Nothing was adopted.*

All scores are on artists the trees had not learned from, shown as right / found.

| Era (songs) | 1.3.0 | With the year | 1.3.0, stricter | 1.3.0, looser |
|---|---|---|---|---|
| 1979–92 (46) | 87.4% / 80.8% | 88.8% / 78.9% | 89.3% / 79.9% | 85.5% / 81.6% |
| 1993–96 (44) | 89.4% / 68.2% | 87.5% / 69.6% | 90.2% / 66.3% | 87.7% / 71.0% |
| 1997–2003 (107) | 86.1% / 67.9% | 84.6% / 68.9% | 87.7% / 65.6% | 84.3% / 69.8% |
| 2004–09 (90) | 83.8% / 70.2% | 84.0% / 69.7% | 85.3% / 68.2% | 82.1% / 71.9% |
| 2010–18 (102) | 81.7% / 63.1% | 83.2% / 62.4% | 83.6% / 61.3% | 80.2% / 65.6% |
| All | 85.5% / 69.9% | 85.5% / 69.7% | 87.1% / 68.0% | 83.8% / 71.8% |

- **The year mostly works as a strictness dial.** It makes the app stricter on the oldest and newest songs and looser on those from 1993 to 2003.
- **The gain on nine recent songs was small in number:** seven fewer wrong links, in three songs. Simply being stricter gives the same 86% right there, but finds a little less (74.5% against 77.8%).
- **Using the year's trees only in the eras where they help** made no reliable difference. Whether it came out slightly ahead or behind depended on how much being right counts against finding more.
- **Separate trees for songs before and since 1997** did no better: 85.0% / 69.9%. Each set has fewer songs to learn from.
- **A strictness for each era,** chosen on some artists and scored on others, beat one strictness for all by 0.1 to 0.2 points of balance between right and found. That is too little to depend on looking up every song's year, which reissues can get wrong.

### How strict the app is, across every version

*28 Dec 2026. The app now has a **How strict** setting: fewer, balanced or more. It adds 0.1 to the odds a rhyme needs, leaves them alone, or takes 0.1 away. Balanced is what 1.3.0 does.*

The same shift was applied to all four releases. Scores are right / found on 657 verses from 389 songs. Those for 1.3.0 are on artists it had not learned from.

| Version | More | Balanced | Fewer |
|---|---|---|---|
| 1.0.0 | 81.2% / 68.2% | 84.9% / 65.6% | 87.6% / 62.6% |
| 1.1.0 | 81.0% / 71.8% | 84.8% / 68.5% | 87.5% / 64.8% |
| 1.2.0 | 81.2% / 72.9% | 84.9% / 69.6% | 87.6% / 65.8% |
| 1.3.0 | 81.9% / 73.5% | 85.5% / 69.9% | 88.4% / 65.4% |

- **Each step trades one for the other.** In 1.3.0, "fewer" is right 2.9 points more often and finds 4.5 points less. "More" finds 3.6 points more and is right 3.6 points less often.
- **Almost all of it happens inside lines.** There, 1.3.0 goes from 67.0% / 57.5% to 76.2% / 43.1%. At line ends it only moves from 92.5% / 85.5% to 94.2% / 82.0%.
- **The newer versions are better, not just looser.** 1.3.0 set halfway to "fewer" (+0.05) is right more often than 1.0.0 (87.1% against 84.9%) and still finds more (68.0% against 65.6%).
- **Chance links follow it.** With the words shuffled, 1.3.0 colors 8.4%, 6.6% and 5.0% of them on more, balanced and fewer.
- **The separate 27-song check agrees.** For 1.3.0: 78.8% / 80.9%, 83.2% / 78.2% and 88.4% / 76.0%.

The dashed "possible" rhymes start from the same odds on every setting, so "fewer" shows more of them: about 3.0 in ten lines, against 2.1 on balanced and 1.2 on more. The figure of 4 in 10 being real was measured on balanced only.

## What predicts how a word is rapped?

*29 Dec 2026.* Condit-Schultz ([2017](https://doi.org/10.18061/emr.v11i2.4961)) wrote down how every syllable in 124 songs was said, with its stress, length and pauses. That makes it possible to test clues. Each was scored on artists it had not learned from, by how much it lowers the surprise at what was heard.

| Change | How often | What predicts it |
|---|---|---|
| "-er" as "uh" ("betta") | 25% of 1,410 | **Before a pause: 53%, elsewhere 16%.** Also length, being rhymed, the word, and the same rapper doing it elsewhere in the song |
| "ten" as "tin" | 11% of 466 | **The same rapper doing it elsewhere,** and the year (under 10% before 1990, about 20% from 2000). Before a pause it was 24% against 8%, but that did not hold up on its own |
| "door" as "doh" | 10% of 473 | Little beyond the word itself |
| Any stressed vowel | 3% of 28,391 | **The word** (13.6% less surprise). Region, year and speed: nothing measurable |

Southern rappers said "-er" as "uh" most, 45% against 12% to 24% elsewhere. With only nine Southern artists, region was not a reliable clue for new ones.

**Better pronunciations would add little.** Giving the app the vowels that were really heard raised right by 0.5 points and found by 0.8 on Condit-Schultz's songs. That is close to the most that guessing vowels could add to the engine as it stands.

**Hearing the delivery would add more.** This is how much each kind of hearing improved the odds for nearby rhymes on those songs:

| Heard | Less surprise |
|---|---|
| Which syllables were stressed | 8.4% |
| Where the pauses fell | 5.3% |
| How long syllables were held | 4.7% |
| The exact vowels | 2.4% |
| Place on the beat | 2.1% |
| All of them | 16.2% |

The same person wrote down the delivery and marked the rhymes, so some of this may be one ear agreeing with itself.

**So the app now guesses the delivery from the words.** Small decision trees learned which syllables tend to be stressed, held long or followed by a pause. On new artists they guess stress right 88% of the time, against 78% for dictionary stress alone. The rhyme trees weigh those guesses.

| On artists it had not learned from | 1.4.0 | Now |
|---|---|---|
| All 657 verses, right / found | 85.5% / 69.9% | 85.6% / **70.4%** |
| Ohriner's verses | 81.8% / 68.2% | 81.9% / 68.3% |
| Condit-Schultz's songs | 88.6% / 71.2% | 88.7% / **72.2%** |
| "Fewer" | 88.4% / 65.4% | 88.5% / 66.0% |
| "More" | 81.9% / 73.5% | 82.5% / 74.0% |
| 27 songs marked by an AI | 83.2% / 78.2% | 84.0% / 78.8% |
| Shuffled words colored | 6.6% | 6.5% |

- **It is a small step.** With 95% confidence, found rose by 0.1 to 1.1 points overall. The gain is on Condit-Schultz's songs. On Ohriner's verses and the 27 songs the changes are within chance.
- **The cutoffs rose by 0.01** to keep right level. That was chosen from three settings on these same verses. A few close calls that were colored are now dashed.
- **Slang spellings** such as "dat", "tha" and "dont" now count as the small words they are. That made no difference to these scores.
- **Tried and dropped:** making "ten" as "tin" likelier at line ends. It changed nothing.

**Published work.** Two peer-reviewed studies bear on this:

- Gilbers, Hoeksema, de Bot and Lowie ([2020](https://doi.org/10.1177/0023830919881479)) compared 16 rappers. In rap, West Coast note lengths varied slightly more than East Coast ones. They did not study vowels.
- [*Pop Song English as a supralocal norm*](https://www.cambridge.org/core/journals/language-in-society/article/pop-song-english-as-a-supralocal-norm/5E830B29413EA647269CCACB7E351F38) (*Language in Society*) reports that region shapes how often US rappers, but not US pop singers, pronounce their r's. Only its summary was read, as the full text could not be opened.

## An independent check of the scores

*29 Dec 2026.* A separate AI agent tested 1.4.0 with its own scoring code. It got the same figures with the original scorer, and found these problems:

- **Spelled-out letters** ("G", "T") were always scored wrong. Counting them properly gives 86.8% right and 70.9% found instead of 85.5% and 69.9%. The tables here keep the older count so versions can be compared.
- **Some artists were on both sides of a split,** such as OutKast and André 3000, and nine of the 657 verses are repeats. Fixing both, and keeping the pronunciation counts apart too, moved the scores by 0.2 points or less.
- **"Right" is a kind measure.** A colored rhyme passes if it matches any one partner within three lines. Counting every linked pair, 77% are right.
- **The odds can be trusted.** Of pairs the app gives 60% to 70%, 66% were real. The average gap was 0.6 points.
- **Careless line breaks do the most harm.** Splitting every line in two cut the scores to 79.9% and 63.0%. Joining lines in pairs gave 81.7% and 60.6%. Real lyrics are not broken that way, as the next section shows.
- **Sure of what?** Resampling artists gives 85% to 89% right and 68% to 74% found.

## Do the app's own line breaks hurt?

No. The app was scored on lyrics broken into lines by researchers, but it reads lyrics from LRCLIB, which can break them elsewhere. To see what that costs, 445 of the 657 marked verses (192 songs, 76 artists) were matched to their LRCLIB lyrics. Each was broken where LRCLIB breaks it, then scored against the same marks. The words stayed as the researchers wrote them, and the engine had not learned from those artists.

| Line breaks | Right | Found | Found at line ends | Found inside lines |
|---|---|---|---|---|
| The researchers' | 86.7% | 71.4% | 85.3% | 51.5% |
| LRCLIB's | 87.0% | 72.2% | 83.8% | 55.6% |
| As many changes, at random places | 85.2% | 67.8% | 80.7% | 49.4% |

- LRCLIB keeps 88% of the researchers' breaks. Where it adds one, it is usually at a pause or a rhyme, which helps the app more than it hurts.
- The result held for both researchers' verses.
- In 22 verses LRCLIB has at least 1.6 times as many lines, and in 10 it has two thirds as many or fewer. Neither group lost anything overall, but both are small.
- So nothing was added to rejoin or split lines. Even a perfect version could only get back to the first row.

The 212 verses left out had no lyrics on LRCLIB, or lyrics whose words differed too much to line up. Lyrics broken carelessly would still do worse.

## Signs of how well a song will go

| What the app can see | Lowest third of verses | Middle | Highest third |
|---|---|---|---|
| Share of line ends it links | finds 52% | 67% | **78%** |
| Syllables per line | 87% right | 87% | **82% right** |
| Rhymes inside each line | 90% right | 85% | **83% right** |

- **The best sign is line ends.** When the app links few of them, it is probably missing a lot in that song.
- **Long, busy lines are riskier,** and so are songs where it colors many words inside lines.
- **By era,** it finds 75% to 76% of rhymes in songs before 1993 and 58% to 67% after. Songs from 1979 to 1986 have the least reliable colors inside lines: about half are right.
- **By artist,** right ranges from 79% to 92% and found from 50% to 81% among the 16 with the most verses. Kendrick Lamar is the hardest to follow (50% found).
- Vocabulary, repetition, small words and slang spellings say little.

## Learning the whole rhyme

*30 Dec 2026, in 1.8.0.*

Up to 1.7.0, hand-written rules found the rhymes and three learned steps corrected them. Now the rules only suggest, and learned trees decide:

1. **Quick look.** Every nearby pair of syllables gets a rough score, and hopeless pairs are dropped.
2. **First look.** The rest are weighed by sound, distance, pauses, guessed delivery, how often each word is rhymed, and how often the two sounds meet at line ends.
3. **Second look.** Each pair is weighed again, now knowing the first scores around it.
4. **Whole rhymes.** Syllables that belong together become stretches of whole words. Each is graded, and the grade decides if it is colored, shown as possible, or dropped.

**Result, on artists it had not learned from.** Each cell shows right / found.

| 657 verses | 1.7.0 | 1.8.0 |
|---|---|---|
| All | 87.1% / 71.5% | **89.2% / 70.8%** |
| At the ends of lines | 94.2% / 85.6% | 93.7% / 86.9% |
| Inside lines | 74.9% / 52.7% | **80.4% / 49.2%** |
| Ohriner's verses | 82.4% / 68.6% | 85.8% / 68.7% |
| Condit-Schultz's songs | 91.0% / 73.9% | 92.0% / 72.5% |
| Syllable stretches colored per ten lines | 13.2 | 13.0 |
| The same, with the words shuffled (lower is better) | 5.0 | **4.2** |

- **How the test was sealed.** The artists were split into five groups. Each was scored by trees, word counts and sound counts that had seen none of its marks.
- **How sure it is.** Resampling the verses puts the change in right at 0.8 to 2.9 points up, and in found at 1.6 down to 0.3 up.
- **27 AI-marked songs:** 84.0% / 78.8% before, 81.0% / 79.6% now. Resampling puts the change in right between 6.2 down and 0.4 up. These include newer styles that the researchers' marks mostly lack.

**What helped, and what did not**

| Idea | Result |
|---|---|
| A second look, and grading whole rhymes | Helped most |
| Unmarked lyrics | 191 songs did nothing. 1,721 songs found about 1 point more, and 5,047 slightly more again. |
| More marked songs | Little: going from 290 to 525 verses to learn from added about 1 point of right |
| Bigger trees | Nothing |

The unmarked lyrics came from LRCLIB. Only counts of words and sounds from them are in [odds.json.gz](../dictionary/odds.json.gz), no lyrics.

**Limits**

- The cutoffs, and how syllables are joined into stretches, were chosen looking at these same scores, so they are probably a little kind.
- It finds fewer rhymes inside lines, which are still where most misses are.
- A lone pair inside one line, with nothing around it ("a cat ran past the other hat"), was shown as possible and not colored. 1.9.0 colors it if the rhyme is perfect.
- An 80-line song takes about 0.6 seconds, up from about 0.2.

## Finding more inside lines

*30 Dec 2026, in 1.9.0.*

1.8.0 found 49% of the rhymes researchers marked inside lines. The aim was 70%.

**How far it could go.** On the eight verses both researchers marked, one found 68.5% of the other's inside rhymes, with 74.8% right. So 70% is about as well as one expert predicts another. Perfect rhymes between two stressed words close together in a line, like "hips / lips", were marked only 65% of the time.

**Where the misses were.** Of 3,656 missed inside rhymes, 38% were found but graded too low, 31% had middling odds, 22% had very low odds, and the rest were never compared or were grouped apart.

**What changed**

1. A lower cutoff inside lines than at line ends.
2. Perfect rhymes in the same line or the next need much less support.
3. New counts from the 5,047 unmarked songs: which sounds share a line or meet in the next, and how often each word has a rhyme close by.
4. Weaker pairs may join a group. A rhyme whose two halves landed in different groups used to vanish; now they are brought together.

**Result, on artists it had not learned from.** Each cell shows right / found.

| 657 verses | 1.8.0 | 1.9.0 |
|---|---|---|
| All | 89.2% / 70.8% | 85.4% / 76.2% |
| At the ends of lines | 93.7% / 86.9% | 93.7% / 88.8% |
| Inside lines | 80.4% / 49.2% | 73.4% / 59.4% |
| Inside lines, "More rhymes, less sure" | 76.2% / 56.3% | 66.1% / 68.7% |
| Inside lines, "Fewer, surer rhymes" | 84.6% / 41.0% | 77.4% / 52.9% |
| Ohriner's verses | 85.8% / 68.7% | 81.3% / 74.8% |
| Condit-Schultz's songs | 92.0% / 72.5% | 89.1% / 77.4% |
| Syllable stretches colored per ten lines | 13.0 | 14.7 |
| The same, with the words shuffled (lower is better) | **4.2** | 5.9 |

- **Inside lines this is mostly a trade.** Loosening 1.8.0 until it is right equally often finds about as much there: 58% against 59%. The model itself gained about 2 points of found at line ends, with right unchanged.
- **Half the inside "mistakes" are fair.** Counting perfect rhymes the researcher left unmarked as right, inside lines are 89.5% right, about the same as before (89.7%).
- **How sure it is.** Resampling the artists puts the change in right at 2.9 to 4.3 points down, and in found at 4.5 to 6.1 up.
- **27 AI-marked songs:** 81.0% / 79.6% before, 80.1% / 83.5% now.
- **By era,** found rose in all four. Inside lines, songs from 1979 to 1989 are still the least reliable (60% right).

**30 more songs, marked by an AI.** Six from each of five eras, 1979 to now, marked before seeing the app's answers. On six verses a researcher had marked, those marks were 69% right and found 76% inside lines, so this is a weaker check. Half the songs were held back until the model was finished. They were scored at a looser default first, then at this one; the model did not change in between.

| 15 held-back songs, inside lines | 1.8.0 | 1.9.0 |
|---|---|---|
| All marked rhymes | 73.8% / 53.6% | 67.5% / 58.3% |
| Found, counting only the clear ones | 62.3% | 69.8% |

**What did not help:** telling the model which researcher it is compared with, and a third look at each pair.

**Limits:** the cutoffs were chosen looking at the 657 verses, so those scores are probably a little kind. The two sets of AI-marked songs are now used up as fresh tests.

## Learning from newer songs

*30 Dec 2026, after 1.9.0. Not released yet.*

**The gap.** One 12-line verse from each of 1,051 songs, 1990 to 2025, by 336 artists. 18 AI agents marked the rhymes from the text before seeing the app's answers. On four verses a researcher had marked, theirs were 96% right and found 98% at line ends, and 87% / 72% inside lines.

| 1.9.0, inside rhymes found | Before 2008 | From 2018 |
|---|---|---|
| All | 68% | 57% |
| Perfect rhymes, a word ends a line | 88% | 87% |
| Perfect rhymes, neither word ends a line | 72% | 71% |
| Near rhymes, a word ends a line | 68% | 61% |
| Near rhymes, neither word ends a line | 42% | 26% |

The drop is gradual, about 6 points every ten years from 2005, with no break in any one year. Line ends stayed near 89%. Rapping speed and words the app has to guess made little difference. Newer songs use more near rhymes, but that explains only a small part. Only 8 of the researchers' verses with a known year are from 2015 or later.

**What changed.** The songs were split by artist. 675 were added to the researchers' verses for learning, each pair counting as much as a researcher's. 375 were sealed. None of the 1,051 is by an artist in the researchers' sets. Repeated words the agents marked as rhymes are ignored.

**Result.** Rhymes found, with each version set to be right as often as 1.9.0:

| | 1.9.0 | Next version | Change (95% range) |
|---|---|---|---|
| 375 sealed songs, inside lines | 62.4% | 66.4% | +4.0 (+1.9 to +6.5) |
| Neither word ends a line | 47.5% | 53.7% | +6.2 (+2.7 to +9.7) |
| At the ends of lines | 88.9% | 90.4% | +1.5 (+0.2 to +2.7) |
| Songs from 2018 on, inside lines | 57% | 60% | +2.9 (-2.0 to +8.7) |
| 657 researchers' verses, inside lines | 59.7% | 61.0% | +1.3 (-0.3 to +3.4) |
| Neither word ends a line | 40.9% | 44.1% | +3.2 (+0.4 to +6.3) |
| At the ends of lines | 89.1% | 90.0% | +1.0 (+0.2 to +2.1) |

As the app runs, on the 657 verses:

| Right / found | 1.9.0 | Next version |
|---|---|---|
| Balanced | 85.4% / 76.2% | 85.7% / 77.2% |
| Balanced, at the ends of lines | 93.7% / 88.8% | 93.8% / 89.6% |
| Balanced, inside lines | 73.4% / 59.4% | 74.1% / 60.6% |
| Fewer, surer rhymes | 88.3% / 72.0% | 88.4% / 73.6% |
| More rhymes, less sure | 80.0% / 81.9% | 79.6% / 82.4% |

**Limits**

- **The sealed songs were scored twice.** The first version chosen had started to show repeated words as rhymes, so it was relearned and scored again. The first scored +3.1 there and +1.9 inside lines on the researchers' verses.
- **The same kind of AI marked the lessons and the sealed songs,** so part of that gain is learning its habits. The researchers' verses are the independent check, and the gain there is smaller.
- The agents read the text, without the music, and mostly looked for line-end and inside rhymes in one reading.
- Counting the new songs at a third of the weight did not help. Double, or going easy on rhymes the agents left out, was about the same.
