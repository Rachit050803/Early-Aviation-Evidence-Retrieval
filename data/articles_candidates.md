# Phase 1c: candidate articles beyond the seeds

**These are SUGGESTIONS ONLY.** Rachit picks the final list and writes it to `data/articles_final.txt`.

## How these were found

- `python -m src.propose_candidates` collected every main-namespace link from the 38 unique seed articles
  (Wilbur and Orville Wright both redirect to "Wright brothers") and ran 12 API searches (listed in `config.yaml`
  under `candidates.search_queries`). It ranked 652 pooled titles and fetched plain text for the top 150:
  `data/articles_candidates_stats.tsv`.
- Ranking by link count mostly surfaced navbox noise: Wright Model B–R, Wright-Patterson AFB, ISBN, cities and so on.
  57 titles were therefore hand-picked for a closer look (`data/candidates_shortlist.txt`).
  `python -m src.candidate_report` then fetched their plain text and the seeds' plain text into
  `data/candidates_review.tsv` (word count, estimated paragraphs, lead text).
- Every reason below comes from that cached text (`data/raw/candidates/`), either the article's lead or a
  sentence found in it. "Words" is the word count of the plain-text extract. "Paras" is the number of non-empty
  paragraphs outside the dropped sections. Paras is only an estimate, because the Phase 1d merge rule is still unknown,
  and lists or tables inflate it.

## Collection size (decided 2026-12-08: Rachit raised the cap to 120; see Round 2 below)

| Set | Articles | Est. paragraphs | Words |
|---|---:|---:|---:|
| Seeds (38 unique) | 38 | 1,381 | 103,594 |
| + Tier A below | 68 | 2,081 | 149,284 |
| + Tier B below (reaches the 80-article cap) | 80 | 2,322 | 167,917 |

Even at the 80-article cap, the collection comes to about **2,300 paragraphs**, short of the fixed **3,000–5,000** range.
About 37% of paragraph lines have fewer than 20 words. If Phase 1d merges short paragraphs, the count will drop
further, probably to roughly 1,800–2,000. Most early-aviation articles are short (the median shortlisted article has
about 1,200 words). Ground rule 5 applies, so nothing has been changed, and the choice is Rachit's:
1. lower the passage range (for example to about 1,500–2,500),
2. raise the article cap (roughly 110–130 articles would be needed to reach 3,000), or
3. change the passage unit (for example, split long paragraphs). This adds little, because paragraphs are already short.

**Decision:** option 2. The cap is now 120 (config.yaml). Round 2 below proposes titles for the extra slots.

## Tier A: most likely to hold evidence (30)

| # | Title | Words | Paras | Why it might hold evidence |
|---:|---|---:|---:|---|
| 1 | Early flying machines | 12,216 | 154 | Survey of aircraft before 1910. It mentions Wright (27×), Whitehead (9×), Langley (9×), Montgomery (10×) and Pearse (3×). Your progress report cites it. It is broad, but it covers exactly the pre-1910 claims. |
| 2 | History by Contract | 719 | 9 | A 1978 book about the 1948 Smithsonian–Wright estate agreement on labelling the Flyer, and the argument that it sidelined Whitehead. |
| 3 | Whitehead No. 21 | 1,073 | 18 | The aircraft in the claimed 14 Aug 1901 flight. It covers the Bridgeport Sunday Herald report and the 1901 Scientific American description. It says there are no in-flight photographs and that historians reject the claim. |
| 4 | Stanley Yale Beach | 1,215 | 25 | Whitehead's early financier, from the Scientific American family. |
| 5 | Charles Doolittle Walcott | 1,800 | 32 | Smithsonian Secretary from 1907. A "Wright Brothers Controversy" section covers the 1914 Curtiss modifications of Langley's Aerodrome and the restoration to its 1903 condition. |
| 6 | John T. Daniels | 488 | 7 | Took the 17 Dec 1903 photograph. Says four flights were made and three were photographed. |
| 7 | Wright Brothers National Memorial | 1,532 | 22 | Says four flights were made from level ground on 17 Dec 1903, after three years of gliding there. |
| 8 | Kitty Hawk, North Carolina | 1,283 | 22 | Has the four flights at Kill Devil Hills, 4 miles south, and why the Wrights chose the area (wind, sand). The rest is about the town, so it also supplies on-topic non-evidence. |
| 9 | Flying Machines Which Do Not Fly | 514 | 8 | NYT editorial of 9 Oct 1903, written after Langley's failed attempt two days earlier. |
| 10 | Steam-powered aircraft | 1,126 | 21 | Timeline that includes du Temple in 1874 and Ader's Éole (9 Oct 1890, 50 m, "inadequate for sustained and controlled flight"). It also mentions Whitehead 4×. |
| 11 | Wright Flyer II | 1,251 | 24 | The 1904 flights: 105 flights and the first full circle. Cited in your progress report. |
| 12 | Wright Model A | 1,953 | 32 | Developed from the 1905 Flyer III, shipped to France in 1907, and part of the 1908–09 Fort Myer military trials. |
| 13 | Voisin 1907 biplane | 2,249 | 31 | Called "Europe's first successful powered aircraft". Farman flew Europe's first flight of over a minute in it, and also a first full circle. Bears on European "firsts". |
| 14 | Ader Avion II | 218 | 3 | Ader's later claim to have flown 100 m in 1892 "is not widely accepted". |
| 15 | Du Temple Monoplane | 391 | 7 | The 1874 steam hop, with ramp assistance, described as a "short hop". Raises the hop-versus-flight question. |
| 16 | Aileron | 4,556 | 50 | Opens with the controversy over who invented the aileron and the Wright–Curtiss patent fight. Also mentions Pearse and Montgomery. Cited in your progress report. |
| 17 | Wing warping | 1,074 | 26 | The Wrights' patented roll-control system. |
| 18 | AEA White Wing | 228 | 8 | Its 1908 ailerons led to a legal dispute with the Wrights. |
| 19 | AEA June Bug | 866 | 17 | 1908: "first American airplane to fly at least 1 km in front of a crowd". Mentions the Wrights 7×. |
| 20 | Ernest Archdeacon | 1,580 | 28 | Co-founded the Aéro-Club de France and offered prizes. He commissioned a copy of the 1902 Wright glider. Mentions the Wrights 12×. |
| 21 | Henri Deutsch de la Meurthe | 1,154 | 15 | Sponsor of the Grand Prix d'Aviation and the Deutsch prize won by Santos-Dumont. |
| 22 | Ferdinand Ferber | 1,507 | 31 | Learned of the Wrights through Chanute and publicised them in Europe. Relevant to how Europe viewed the Wrights' claims. |
| 23 | Stephen M. Balzer | 443 | 6 | His engine for Langley was "heavily modified" and used in Langley's craft. |
| 24 | Thomas Selfridge | 1,651 | 18 | Killed in 1908 as a passenger with Orville at Fort Myer. He was also an AEA member and designed Red Wing. |
| 25 | Robert Esnault-Pelterie | 1,524 | 34 | His glider copied the 1902 Wright glider, but he found wing warping didn't work and dropped it. Bears on three-axis control. |
| 26 | Blériot VIII | 450 | 8 | The first combination of joystick and foot rudder. Says Esnault-Pelterie had a similar stick the year before. |
| 27 | Wilhelm Kress | 256 | 4 | Brief hops in 1901 with an over-heavy engine, and a control stick in 1900. |
| 28 | Francis Herbert Wenham | 782 | 10 | Early wind tunnel. A quoted writer suggests Wenham influenced the Wright gliders and the 1903 Flyer. |
| 29 | Daniel J. Maloney | 765 | 11 | Pilot of the 1905 Montgomery glider flights. |
| 30 | Charles Harvard Gibbs-Smith | 826 | 19 | Early-aviation historian. Mentions Ader 4× and his study of the Wright papers. |

## Tier B: possible, weaker or mostly context (12)

| # | Title | Words | Paras | Why it might hold evidence |
|---:|---|---:|---:|---|
| 31 | Aviation in the pioneer era | 5,992 | 50 | Covers 1903–1914 and calls the Wrights' 1903 flight "generally accepted" as first. Mentions Wright 29× and Santos 9×. Broad. |
| 32 | Santos-Dumont number 6 | 1,028 | 17 | The airship that won the 1901 Deutsch prize. Same person, different craft (like the progress report's "Airship" grade-1 example). |
| 33 | Santos-Dumont Demoiselle | 1,362 | 26 | Santos-Dumont's later light monoplanes. |
| 34 | Antoinette (manufacturer) | 1,002 | 13 | French light-engine maker founded in 1903, later a builder of aircraft. |
| 35 | Léon Delagrange | 1,124 | 21 | Early Voisin customer. Competed with Farman in 1908. |
| 36 | George Cayley | 1,656 | 19 | Designed the first glider reliably reported to carry a human. |
| 37 | Alphonse Pénaud | 735 | 11 | A Pénaud-type toy helicopter was given to the Wrights in 1878. |
| 38 | Louis Pierre Mouillard | 697 | 7 | Chanute patented his design in 1897. Wilbur called him a "missionary of the flying cause". |
| 39 | Jean Marie Le Bris | 1,250 | 21 | Glider flight in 1856. |
| 40 | Lawrence Hargrave | 1,096 | 26 | The box kite was the basis of early biplanes. Lifted himself under kites in 1894. |
| 41 | Grande Semaine d'Aviation de la Champagne | 2,008 | 22 | The 1909 Reims meet, won by Curtiss. Mostly on-topic non-evidence. |
| 42 | Tom D. Crouch | 683 | 8 | Smithsonian aviation historian who chaired the 2003 centennial board. Says little in substance. |

## Optional: on-topic but rarely evidence

These suit the project's focus on on-topic passages crowding out evidence: Katharine Wright Haskell (2,265 words,
18 paras), Milton Wright (bishop) (1,399, 23), Dayton Aviation Heritage National Historical Park (930, 15).

## Looked at and not recommended

| Title | Reason |
|---|---|
| Jane's All the World's Aircraft | **The current revision never mentions Whitehead or a 2013 editorial**, though your progress report's Q1 example relies on one. That passage may sit in a seed article instead (Gustave Whitehead / Claims to the first airplane flight). To check in Phase 2. |
| Science Museum, London | The current extract never mentions Wright or the Flyer, though the progress report uses it as a Q7 grade-0 example. If it is wanted as a pure distractor, it works (3,777 words, 108 paras). |
| Airship / Steam engine | Very broad (11,885 and 8,054 words). The progress report uses them as examples (Airship graded 1, Steam engine graded 0), but the Steam engine extract never mentions aircraft. |
| National Air and Space Museum | Mentions the Wright Flyer once. Mostly about the museum building. |
| Aéro-Club de France, Aero Club of America, Fédération Aéronautique Internationale | Mostly lists of award winners and records, which inflate the paragraph count. Only a few sentences of history. |
| Aircraft engine, Adverse yaw, Aircraft flight control system | General technical articles. The engine article's history is a one-line timeline. |
| Farman III, Samuel Franklin Cody, John Alexander Douglas McCurdy | 1908–1909 and later, outside the disputed claims. |
| Wright Model B–R, Wright Company, memorial and heritage pages, cities | Navbox links with little or no evidence. |

## Seed title notes from Phase 1b (for the final list)

- "Claims to the first powered flight" now redirects to **Claims to the first airplane flight**.
- "1902 Wright Glider" redirects to **Wright Glider** (it covers all the Wright gliders).
- "Samuel Pierpont Langley" → **Samuel Langley**; "Kill Devil Hills" → **Kill Devil Hills, North Carolina** (a town article);
  "John J. Montgomery" → **John Joseph Montgomery**; "Félix du Temple" → **Félix du Temple de la Croix**.
- Wilbur Wright and Orville Wright have no separate articles; both redirect to **Wright brothers**.

---

# Round 2 (after the cap was raised to 120)

**SUGGESTIONS ONLY.** Found with `python -m src.propose_round2`, using as link sources the 38 seeds plus the 45 round-1
picks (`data/candidates_round1_picks.txt`), and 18 new searches (`config.yaml` → `candidates.round2`). That gave
1,674 pooled titles. 54 were hand-picked for review (`data/candidates_shortlist_round2.txt`) and checked them with
`python -m src.candidate_report --shortlist data/candidates_shortlist_round2.txt --out data/candidates_review_round2.tsv --no-seeds`.
As in round 1, every reason comes from the cached plain text.

## Slot budget

| Set | Articles | Est. paragraphs (no merging) |
|---|---:|---:|
| Seeds + round-1 Tier A + Tier B + 3 optional | 83 | 2,378 |
| + all of Tier C below | 110 | 3,022 |
| + 10 of Tier D below | 120 | 3,179 |

**The size still depends on the missing merge rule.** Phase 1d's text stops at "Merge any". If it means "merge any
paragraph under N words into the previous one", the 120-article set would come to about 2,880 at N = 10,
2,600 at N = 20, and 2,410 at N = 30. That is below 3,000 for any N ≥ about 5. This can only be settled once the full
1d text is available; nothing has been changed.

## Tier C: strong (27)

| # | Title | Words | Paras | Why it might hold evidence |
|---:|---|---:|---:|---|
| 1 | Waitohi | 679 | 12 | Pearse's farming district. Says he built and flew aircraft there in 1902–04 and "managed to achieve powered flight" (relevant to the Pearse claim). |
| 2 | Mozhaysky's airplane | 799 | 10 | Steam monoplane that "reputedly" took off with ramp assistance and flew 20–30 m in 1884. |
| 3 | Vuia 1 | 1,461 | 30 | Vuia's aircraft, first flown 18 Mar 1906 at Montesson. Mentions Santos 5× and Ader, Langley and Wright. |
| 4 | Ellehammer semi-biplane | 295 | 7 | Flown in Denmark in 1906 with weight-shift control. |
| 5 | Kress Drachenflieger | 480 | 8 | 1901: taxied, but "lacked sufficient power to fly". Wrecked on 3 October. |
| 6 | Derwitzer glider | 109 | 7 | Lilienthal's 1891 glider, flights of up to 25 m. |
| 7 | Albert Francis Zahm | 695 | 21 | Testified in the 1910–14 Wright–Curtiss lawsuits. Mentions Curtiss 8×, Wright 10× and Langley 2×. |
| 8 | Griffith Brewer | 256 | 4 | Flew with Wilbur at Le Mans in Oct 1908. Says the Wrights "had many other doubters in Europe" before those demonstrations. |
| 9 | Hart O. Berg | 4,184 | 47 | The Wrights' business agent in Europe. Mentions Wright 49×. |
| 10 | Paul E. Garber | 931 | 14 | First head of the Smithsonian's National Air Museum. |
| 11 | Aeronautical Division, U.S. Signal Corps | 5,607 | 83 | Bought the first military aircraft in 1909. Mentions Wright 47× and Curtiss 17×. |
| 12 | AEA Red Wing | 325 | 12 | 12 Mar 1908: "first public demonstration of a powered aircraft flight in the United States". |
| 13 | AEA Silver Dart | 1,242 | 25 | First controlled powered flight in Canada, 23 Feb 1909. |
| 14 | Curtiss No. 1 | 286 | 10 | Curtiss's first independent aircraft (Gold Bug). |
| 15 | Morris Park Aerodrome | 4,863 | 48 | "First flying field in the nation" (1908–09). Mentions Curtiss 15× and patents 6×. |
| 16 | Louis Paulhan | 1,537 | 17 | Mentions Wright 5×, Curtiss 4× and patents 2×. |
| 17 | Wright Company | 459 | 8 | The Wrights' 1909 company. Mentions patents. |
| 18 | Curtiss Aeroplane and Motor Company | 1,346 | 16 | Curtiss and Herring's company, the other side of the patent war. ("Herring-Curtiss Company" redirects here.) |
| 19 | Antoinette 8V | 246 | 18 | Levavasseur's 1902 V8 engine. |
| 20 | Léon Levavasseur | 721 | 11 | Antoinette engine and aircraft designer. |
| 21 | Horatio Frederick Phillips | 401 | 8 | Multiplane machines and aerofoil research. |
| 22 | Victor Tatin | 260 | 4 | 1879 compressed-air model that took off under its own power. |
| 23 | Charles de Lambert (aviator) | 432 | 6 | Early European aviator. Mentions Wright 5× and the Flyer 2×. |
| 24 | Frank P. Lahm | 5,343 | 52 | Met the Wrights in 1907 and became the Army's first certified pilot in 1909. |
| 25 | History of hang gliding | 5,185 | 107 | Mentions Lilienthal 13×, Pilcher 6×, Montgomery 4× and Chanute 3×. Weight-shift versus control surfaces (three-axis control claim). |
| 26 | Ella Pilcher | 1,222 | 13 | Percy Pilcher's sister and co-builder of his 1890s gliders. |
| 27 | Hubert Latham | 4,212 | 46 | 1909 Channel attempts and records in Antoinette aircraft. Mentions Wright 4×. |

## Tier D: fillers, mostly on-topic non-evidence (14; about 10 needed to reach 120)

| Title | Words | Paras | Note |
|---|---:|---:|---|
| Benjamin Foulois | 4,890 | 47 | Learned to fly the Army's first Wright planes. Mentions Wright 20×. |
| Blériot III | 486 | 9 | Blériot–Voisin aircraft, 1905–06. Failed to fly. |
| Blériot VII | 486 | 15 | Early Blériot monoplane. |
| Blériot XI | 4,965 | 187 | The 1909 Channel crossing. Paras inflated by specification lists. |
| Box kite | 424 | 4 | Invented by Hargrave in 1893 for manned flight. |
| Santos-Dumont's experiments in Monaco | 1,473 | 19 | 1902 airship flights. Same person, different craft. |
| Gordon Bennett Trophy (aeroplanes) | 1,598 | 17 | Air race from 1909. Mentions Wright 6× and Curtiss 4×. |
| Daily Mail aviation prizes | 173 | 3 | Prizes from 1906, including Blériot's Channel prize. |
| Frederick Walker Baldwin | 605 | 8 | AEA member. "First Canadian and British subject to fly an airplane" (1908). |
| Thomas Scott Baldwin | 1,000 | 18 | Balloonist and airship builder. Mentions Curtiss 6×. |
| Langley Gold Medal | 186 | 22 | Smithsonian medal from 1909. Mostly a list of recipients. |
| Gallant Journey | 1,014 | 13 | 1946 film about Montgomery. Strong on-topic distractor. |
| Hawthorn Hill | 392 | 7 | Orville's post-1914 home. On-topic distractor. |
| The Wright Brothers (book) | 779 | 5 | McCullough's 2015 book. |

## Round 2: looked at and not recommended

| Title | Reason |
|---|---|
| Scientific American | The current extract never mentions Whitehead, aviation or the Wrights. |
| Smithsonian Institution | Mentions Langley once and never mentions the Wrights. |
| Alexander Graham Bell | 10,632 words, mostly about the telephone (patent 36×). |
| Château de Bagatelle, Fort Myer, Le Mans, Issy-les-Moulineaux | Place articles with at most one or two mentions of aviation. |
| Port-Aviation, Anzani 3-cylinder fan engines, Antoinette IV / VII, Charles Voisin | 1909 and later, or too thin. |
| "1903 in aviation", "Timeline of aviation in the 19th century", "List of aircraft (pre-1914)" | Year, list and timeline pages, filtered as broad. They could hold dated facts, but they are lists. |
