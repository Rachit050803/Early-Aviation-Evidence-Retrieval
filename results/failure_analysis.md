# Failure analysis: ten failures, grouped by cause

**What counts as a failure.** A passage that the cross-encoder runs (`ce` or `ce_narr`) placed in the top 3 for a query but that is labeled 0 or 1 (no evidential value). This is the problem the project studies: on-topic or look-alike passages crowding real evidence out of the top ranks. The table gives each case's rank in all five runs ("–" = not in that run's top 50). Labels come from `qrels/qrels.txt`.

The "overlap" column lists content words a passage shares with the claim or the narrative. It was computed with the snippet in the reproduction note at the bottom.

## Group A: Different subject, same claim pattern (3 cases)

The passage has the same sentence pattern or the same kind of evidence as the claim, but it is about a different aviator or aircraft. The cross-encoder rewards the matching pattern and ignores that the subject is wrong.

| # | Query | Passage (label) | bm25 | ce | ce_narr | minilm | bge | What happened |
|---|---|---|---|---|---|---|---|---|
| A1 | Q05 (Ader's Éole, 1890) | `santos_dumont_14_bis_0011` (0) | 7 | **2** | 27 | – | – | "Some contend that the 14-bis … was the first true airplane" matches the claim's "Some consider the Éole to have been the first true aeroplane" almost word for word, but it is about Santos-Dumont. Adding the narrative pushed it down to 27. |
| A2 | Q11 (Vuia's 1906 hops) | `claims_to_the_first_airplane_flight_0054` (0) | **2** | **2** | **2** | 4 | 5 | Jatho "is generally credited with making powered airborne hops … He claimed a hop of 18 m" has the same structure as "Vuia is credited with a powered hop of 11 m … later claimed a powered hop of 24 m". Every system ranks it in its top 5. |
| A3 | Q04 (Pearse, 31 March 1903) | `preston_watson_0065` (0) | 16 | **3** | 15 | 30 | 6 | It covers witnesses recalling a flight decades later, the year 1903, and the need to pre-date the Wrights. That is the same kind of evidence the claim describes, but for Preston Watson, not Pearse. |

## Group B: Right subject, wrong aspect (3 cases)

The passage is about the claim's own aircraft or person but says nothing that helps check the claim. This is the "on-topic but useless" pattern from the project proposal. All five runs are affected, and the cross-encoder with the claim alone (`ce`) is especially prone to it.

| # | Query | Passage (label) | bm25 | ce | ce_narr | minilm | bge | What happened |
|---|---|---|---|---|---|---|---|---|
| B1 | Q08 (Wright launch rail, no official witnesses) | `flying_machines_which_do_not_fly_0005` (1) | 6 | **1** | **2** | **1** | **1** | One sentence: on 17 December 1903 the Wrights "disproved the New York Times" with a successful flight. It overlaps the claim on date, names and "flight", but says nothing about the rail or the witnesses. Three of the five runs rank it first. |
| B2 | Q20 (Flyer III practical in 1905) | `wright_model_a_0011` (1) | **2** | **3** | **2** | **2** | 4 | Flyer III was a prototype in 1908 and was restored in the 1940s. It names the aircraft and its "original 1905 configuration" but says nothing about how it performed. Every run puts it in the top 4. |
| B3 | Q16 (Montgomery's 1880s glides) | `gallant_journey_0001` (1) | 17 | **2** | 8 | **2** | 18 | This is the plot of a 1946 film. It states as fact that Montgomery was "the first American to ever fly a glider in 1883", which sounds like strong evidence but is fiction. The narrative rates portrayals as 1, and adding it moved the passage from 2 to 8. |

## Group C: Narrative drift (4 cases, `ce_narr` only)

Adding the narrative to the query pulls in passages that `ce` ranked low. Two mechanisms show up:

- **Negated text treated as wanted.** The cross-encoder reads the narrative as plain text, so a Grade 1 line that names off-target material ("such as the unmanned model flights of 1896") attracts passages about exactly that material.
- **Generic narrative vocabulary.** Words like "credit", "disputed", "counts as flight" and "evidence" match passages about other claimants' disputes. The claim-specific anchors (names, dates) carry less weight in a 176-token query than in a 44-token one. Those are the median token counts for claim + narrative and for the claim alone, with the cross-encoder's tokenizer.

| # | Query | Passage (label) | bm25 | ce | ce_narr | What happened |
|---|---|---|---|---|---|---|
| C1 | Q06 (Langley's 1903 crashes) | `langley_aerodrome_0002` (1) | 27 | 12 | **3** | It describes Langley's unmanned model flights of 1896. The narrative's Grade 1 line names "the unmanned model flights of 1896" as off-target, and words that appear only in the narrative ("1896", "unmanned", "model", "houseboat", "Potomac") match this passage. |
| C2 | Q16 (Montgomery's 1880s glides) | `claims_to_the_first_airplane_flight_0013` (0) | **1** | 6 | **3** | "Santos-Dumont's 1906 claim … never seriously disputed … few authorities credit his as the first … questioned the effectiveness of his controls." It matches the narrative's "who credits or disputes them" and "controlled", but it is about another aviator. |
| C3 | Q05 (Ader's Éole, 1890) | `early_flying_machines_0080` (0) | 44 | 36 | **2** | Moy's unmanned 1875 Aerial Steamer, "the first steam-powered aircraft to have left the ground under its own power". The narrative stresses "whether that counts as flight", and this passage makes that kind of judgment, but about a different machine. |
| C4 | Q08 (Wright launch rail, no official witnesses) | `preston_watson_0058` (0) | 8 | 5 | **1** | It discusses claims that Preston Watson flew before the Wrights in 1903. The narrative's "counterarguments … the Wrights' later public flights" and "evidence" vocabulary lifted it from rank 5 to rank 1. |

## What the groups suggest

- **Group B is the original problem.** Passages that name the right aircraft but carry no evidence still reach the top 3 in every system. `ce` alone does not fix this: its mean P@10 of 0.695 still leaves about 3 of every 10 top-10 slots to passages labeled 0 or 1.
- **The narrative helps with groups A and B but adds group C.** It pushed A1 from rank 2 to 27 and B3 from 2 to 8. Group C shows the cost: it is the main reason `ce_narr` trails `ce`. Mean nDCG@10 is 0.761 against 0.843 (p = 0.006, two-sided paired randomization test, 10,000 permutations), and `ce_narr` is better on only 5 of the 20 queries (Q04, Q08, Q10, Q13, Q18).
- **Truncation is not the cause.** With claim + narrative, only 0.5% of passages exceed the cross-encoder's 512-token input. The cause is more likely that the model was trained on short web queries (MS MARCO) and does not handle instructions like "Grade 1: …" or "not useful". Untested ideas: drop the Grade 1 lines and negated sentences from the query, use only the narrative's Grade 3 line, or interpolate the `ce` and `ce_narr` scores.
- **One more case had no clear cause.** For Q09, `ce_narr` lifted `richard_pearse_0014` (witness dates for Pearse's flights, label 0) from rank 32 to rank 3. It shares no words with the narrative. It may be a general dilution of the claim's anchors ("1902 glider", "three-axis"), but this could not be confirmed, so it is not counted above.

*Reproduction:* ranks are from `runs/*.txt`. Labels are from `qrels/qrels.txt`. The overlap words are lowercase alphanumeric tokens longer than 2 characters, with a short stop-word list removed, intersected between the passage and the claim or the narrative.
