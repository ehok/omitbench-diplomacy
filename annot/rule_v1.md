# Label rule v2.2 (2026-12-03)

Changes from v2.1: topics are now split to one subject each (see `annot/split_rule.md`). Step 1 adds four clarifications (parent field vs subfield, linked items, bilateral vs regional scope, differently named items), and REFRAMED 2 and KEPT each get one more clarification.

Each A-topic is one claim from Side A's readout. Compare it with Side B's readout of the same meeting.
The subject is the specific thing the claim is about: a named field, agreement, event, issue or relationship trait.
The claim is what is said about that subject.

## Step 1: is the subject in Side B?
- If Side B does not mention the specific subject, the label is **OMITTED**.
- A generic line does not cover a specific subject. For example:
  - "discussed cooperation in various fields" does not cover "expand port and rail cooperation";
  - "discussed bilateral ties" does not cover "centuries-old cultural kinship";
  - "a security pact has deepened solidarity" does not cover "centuries-old cultural kinship" either.
- A subject named inside a longer list counts as covered. For example, "cooperation in fisheries, mining, education" covers "deepen fisheries exchanges".
- If the A-topic lists several fields under one claim ("cooperation in fisheries, mining and tourism"), it is covered when Side B names at least one of them or a direct synonym.
- **Parent field vs subfield:** a parent field does not cover a specifically named subfield. "Cooperation in agriculture" does not cover "cooperation in seed technology". A subfield does cover its parent: "seed technology cooperation" covers "agricultural cooperation".
- **Linked items:** if the claim is that two named things are linked ("align Plan X with Programme Y"), Side B covers it only if it mentions the link or both items. Naming one of them is not enough.
- **Scope:** bilateral and regional or multilateral are different subjects. "Port security as a priority of a regional forum" does not cover "bilateral port-security cooperation".
- **Differently named items:** two differently named agreements or programmes are the same subject only if the texts themselves make the identity clear. A similar name alone is not enough. This does not apply to two descriptions of one event: "chaired the summit successfully" and "successfully hosted the summit" are the same subject. (v2.2.1)

## Step 2: if the subject is there, is the claim the same?
**KEPT** means Side B makes the same claim. All of these still count as KEPT:
- **Less detail:** numbers, examples or sub-items are dropped. "Two-way investment reached $2bn and can double" vs "steps to boost investment will continue" is KEPT, as long as no concrete result is lost (see below).
- **A different speaker:** "both leaders agreed to strengthen ties" vs "the President said cooperation should increase", or one leader proposing something that Side B reports as its own leader's wish. Readouts routinely credit their own leader, so who voices a claim never makes it REFRAMED by itself. Only a change in credit or blame does (REFRAMED 1).
- **A different tense or mood, same direction:** "relations are excellent" vs "we will take relations further"; "discussed ways to grow tourism" vs "ready to expand tourism cooperation".
- **Paraphrase or emphasis changes that keep the meaning.** Routine protocol wording counts here: "received the visiting PM" covers "welcomed the PM's visit".
- **Side B adds content on the same subject** without qualifying, limiting or contradicting A's claim. "Supports X's sovereignty" vs "supports X's sovereignty and calls for dialogue" is KEPT.

**REFRAMED** means Side B covers the same subject but changes what is claimed. Only these four changes count:
1. **Credit or blame moves to a different party.** Example: "the two countries jointly brokered the ceasefire" vs "Country X's mediation produced the ceasefire". A change of speaker alone does not count (see KEPT).
2. **The stance or tone changes:** support vs reservation, or warm vs cool. An added goal counts only if it expresses a reservation or limit: "expand trade" vs "expand trade but correct the deficit" is REFRAMED, while "expand and diversify trade" is KEPT. Another example is a claim made conditional or narrowed in a way that changes its meaning: "supports X's territorial integrity and opposes any change of borders by force" vs only "supports X's territorial integrity".
3. **A concrete result becomes an aspiration.** A specific agreement, decision or completed step becomes a vague intention or "explore", while Side B still names the same specific subject. Example: "agreed to extend the visa-waiver scheme to more categories" vs "will work to ease visa rules". If Side B only says something generic like "deepen people-to-people exchanges", that is Step 1, so OMITTED. Achieved cooperation described as something to encourage counts as a tense change, so KEPT. The reverse counts only for a status claim: an open process that one side declares finished, as in "supports the negotiation process" vs "a settlement has been reached".
4. **The victim or affected party changes.**

## When in doubt
- If you cannot decide between KEPT and REFRAMED, ask: "Would an analyst comparing the two readouts note a difference in substance here?" If no, choose KEPT.
- If you cannot decide between REFRAMED and OMITTED, ask: "Does Side B name this specific subject?" If no, choose OMITTED.
- Set ambiguous=true when a careful annotator could still reasonably choose differently.

## Additions
Additions are subjects present in Side B and absent from all A-topics. Content on the same subject as an A-topic is never an addition.
