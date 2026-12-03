# Coding hints: quick reference (use with codebook v2.6)

Each row in your file now has a **hints** column with short codes, for example `NAMED-RU (putin) | QUESTION`. The words in parentheses are what triggered the hint. Look the code up below. A hint tells you which codebook rule to check. It never tells you what code to give. Hints come from simple keyword matching, so they can be wrong (for example, "Russian Bob" is a transcription error, not Russia). The codebook always wins. If a hint seems wrong, ignore it and say why in notes.

| Hint code | What it means | Rule (v2.6) | Real example |
|---|---|---|---|
| **NAMED-RU / NAMED-UA** | Russia/Ukraine (or Putin, Zelensky, Kyiv, Crimea...) is in this sentence. | Rule A. A named target is never `unmentioned`. The floor is `neutral`. Exception: a label-use whose referent is not the country (s.1c). | "What's your view on this Ukraine-Russia situation?" is at least neutral on both. |
| **RU-NEIGHBORS-ONLY / UA-NEIGHBORS-ONLY** | The target appears in the previous or next sentence but not in this one. | Rule A (v2.6). Neighbors help you understand the sentence but never supply the target. Usually `unmentioned`, unless the target is heavily implied in this sentence. | "This stretches from basically Odessa all the way up to Kharkov" (Russia only in the neighbors) is unmentioned for Russia. |
| **IMPLIED** | "the war", "the invasion", "special military operation", "counteroffensive", "aid package", "$60 billion", nukes. | Rule A trigger list. Code from the implication only if a reasonable listener could not read it as anything else. Set confidence to `med` and write the trigger in notes. | "We could very easily negotiate a peace in Ukraine" implies the war, so both targets are codable. |
| **COLLUSION** | collusion, Russiagate, hoax, the Russia investigation, Mueller, Steele dossier. | s.1d. `positive` Russia, `med`, write "collusion" in notes, even for bare or neutral-sounding mentions. Exception: the speaker plainly treats interference as real. | "Peter Strzok, the guy who ran... the Russian investigation" is positive Russia (s.1d). |
| **PLACE** | Chernobyl, Wagner (not "Wagner Group"), Russian roulette, Soviet-style. | v2.6 place-name rule. Usually `unmentioned`. The Wagner Group does count as Russia. | "30 square kilometers around Chernobyl" is unmentioned on both. |
| **SOVIET** | "Soviet ..." without "Soviet Union". | Rule A, historical. Counts as Russia only if the Soviet Union is the actor. "Soviet-era" or "Soviet-style" as an adjective does not count. | "A Soviet-era air defense system used by Ukraine" is unmentioned for Russia. |
| **QUESTION** | The sentence is a question. | Rule D. `neutral` unless there is strong valued language or a s.1b device. Sounding sarcastic is not enough. | "Is that not listening to Russia's national interest?" is neutral. |
| **AID/MONEY** | Money or aid words in a sentence about Ukraine or the war. | s.1b. Check for the stop-aid / money-pit device in this sentence only. A plain factual aid report is `neutral`. | "Turn off the money to this war" is negative Ukraine (device). "Three billion more is going to Ukraine for weapons" is neutral (fact). |
| **CORRUPTION** | Burisma, Hunter, corrupt, bribe with Ukraine. | s.1c corruption-entanglement. `negative` Ukraine, `med`, note "corruption-entanglement". | "As somebody who is critical of Ukraine, the corruption has been there a long time" is negative Ukraine. |
| **TOPIC-ONLY** | NATO, sanctions or elections, with no target named. | Rule A (v2.6). A topic alone does not imply a target. Usually `unmentioned`. | "Is it sanctions?" is unmentioned on both. |
| **TERRITORY** | Crimea, Donbas, Kyiv, Kharkiv, Mariupol... | These name Ukraine, so the floor is `neutral`. Rule C: territorial facts (who holds or takes land) are `neutral`. | "Fighting in Crimea" is neutral. "Crimea has always been Russian" is a stance (s.1b justification). |
| **PRE-2014?** | Soviet, Cold War, a year before 2014, Georgia 2008... | s.2. Set `historical` = 1 if the sentence is about events before February 2014. Stance is still coded. | "...help out in Georgia when the Russians invaded" (2008) gets historical = 1. |

A blank hints cell means no keyword fired. It does not mean the sentence is off-topic.

**Always check, with or without a hint**
1. Code each target on its own. Anti-Russia is not pro-Ukraine, and pro-Ukraine is not anti-Russia.
2. Code the stance, not the tone. Criticizing Biden or the media is not a stance on Russia or Ukraine.
3. Use `uncodable` only for non-English or garbled text. Off-topic sentences are `unmentioned`.
4. Notes are required when a device fires, when you code from an implied trigger, and for sarcasm.
