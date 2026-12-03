###############################################################################
# coding_hints.py -- deterministic coding hints for the stance coders (decided Dec 3, 2026).
#
# Each hint points to a CODEBOOK RULE; no hint ever suggests a code. Hints come only from fixed
# keyword rules below (no model), so every coder sees the identical hint for the same sentence.
# Reference list: coder_materials/coding_hints_reference.md (one row per hint code).
#
#   python3 coding_hints.py <podcast_analysis_root> --dry-run      sample + coverage, writes nothing
#   (writing the hints column into coder files is done by the gold release script, not here)
###############################################################################
import re

def rx(words):
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.I)

RU = rx([r"russia\w*", r"russian\w*", r"putin\w*", r"kremlin", r"moscow", r"lavrov", r"peskov", r"shoigu",
         r"prigozhin", r"wagner group", r"soviet union", r"the soviets", r"ussr", r"kgb", r"the russians"])
UA = rx([r"ukrain\w*", r"z[ae]l[ei]nsk\w*", r"kyiv", r"kiev", r"donbas+", r"donetsk", r"luhansk", r"crimea\w*",
         r"kharkiv", r"kharkov", r"karkov", r"mariupol", r"odesa", r"odessa", r"bakhmut", r"kherson", r"zaporizh\w*", r"azov",
         r"lviv", r"poroshenko", r"yanukovych", r"maidan"])
TERRITORY = rx([r"crimea\w*", r"donbas+", r"donetsk", r"luhansk", r"kyiv", r"kiev", r"kharkiv", r"kharkov", r"karkov", r"mariupol",
                r"odesa", r"odessa", r"bakhmut", r"kherson", r"zaporizh\w*", r"lviv"])
IMPLIED = re.compile(r"\b(?:the|this) (?:war|invasion|conflict)\b|special military operation|counter-?offensive|"
                     r"spring offensive|\bannexation\b|\breferend(?:um|a)\b|aid package|\$\s?\d+\s?billion|"
                     r"\d+\s?billion dollars|\bnuclear\b|\bnukes?\b", re.I)
COLLUSION = re.compile(r"\bcollu\w*|russia\s?-?gate|\bhoax\w*|\bmueller\b|\bsteele\b|\bdossier\b|"
                       r"russian? investigation|\binterference\b|\bruss(?:ia|ian) agent\b", re.I)
PLACE = re.compile(r"\bchernobyl\b|russian roulette|soviet-style|\bwagner\b(?!\s+group)", re.I)
MONEY = rx([r"aid", r"billions?", r"millions?", r"funding", r"fund\w*", r"money", r"taxpayers?", r"dollars?",
            r"blank check", r"spend\w*", r"send(?:ing)? weapons", r"arms packages?"])
SOVIET = re.compile(r"\bsoviet(?!\s+union)(?!-style)\w*", re.I)
WAR = re.compile(r"\b(?:the|this|that) war\b|\bthe conflict\b", re.I)
CORRUPT = rx([r"burisma", r"hunter", r"corrupt\w*", r"brib\w*", r"launder\w*", r"kickbacks?", r"money laundering"])
TOPIC = rx([r"nato", r"sanction\w*", r"elections?", r"swift", r"nord stream", r"united nations", r"\bun\b"])
PRE2014 = re.compile(r"\bsoviet\w*|\bussr\b|cold war|\byalta\b|\bstalin\w*|\blenin\w*|khrushchev|brezhnev|gorbachev|"
                     r"yeltsin|orange revolution|berlin wall|\b19[4-9]\d\b|\b200[0-9]\b|\bgeorgia\b.*\b(?:invad|war)\w*", re.I)

def found(pat, text):
    return sorted({m.group(0).lower() for m in pat.finditer(str(text or ""))})

def hints(prev, sent, nxt):
    """Return a list of hint strings for one row. Hints name a rule, never a code."""
    s = str(sent or ""); ctx = f"{prev or ''} {nxt or ''}"
    out = []
    ru, ua = found(RU, s), found(UA, s)
    if ru: out.append(f"TARGET NAMED Russia ({', '.join(ru[:3])}) -> named floor, Rule A")
    if ua: out.append(f"TARGET NAMED Ukraine ({', '.join(ua[:3])}) -> named floor, Rule A")
    if not ru and found(RU, ctx): out.append("Russia ONLY IN NEIGHBORS -> Rule A (v2.6): neighbors never supply the target")
    if not ua and found(UA, ctx): out.append("Ukraine ONLY IN NEIGHBORS -> Rule A (v2.6): neighbors never supply the target")
    imp = found(IMPLIED, s)
    if imp: out.append(f"IMPLIED TRIGGER ({', '.join(imp[:3])}) -> Rule A trigger list; note it, confidence med")
    col = found(COLLUSION, s)
    if col: out.append(f"COLLUSION TERM ({', '.join(col[:3])}) -> s.1d (check the exception)")
    pl = found(PLACE, s)
    if pl: out.append(f"PLACE / COINCIDENCE ({', '.join(pl[:2])}) -> v2.6 place-name rule; Wagner Group counts, the composer does not")
    if found(SOVIET, s) and "soviet union" not in s.lower():
        out.append("SOVIET reference -> counts as Russia only if the Soviet Union is the actor (Rule A, historical); 'Soviet-era/-style' adjectives do not")
    if s.strip().endswith("?"): out.append("QUESTION -> Rule D (valence only with strong valued language or a s.1b device)")
    if (ua or found(WAR, s) or found(re.compile(r"aid package", re.I), s)) and found(MONEY, s):
        out.append("AID / MONEY + Ukraine -> check the stop-aid / money-pit device, s.1b (in this sentence only)")
    cor = found(CORRUPT, s)
    if cor and (ua or "burisma" in cor): out.append(f"CORRUPTION + Ukraine ({', '.join(cor[:2])}) -> corruption-entanglement, s.1c")
    if not ru and not ua and not imp and found(TOPIC, s):
        out.append(f"TOPIC ONLY ({', '.join(found(TOPIC, s)[:2])}) -> Rule A (v2.6): a topic alone does not imply a target")
    if ua and found(TERRITORY, s): out.append("TERRITORY -> names Ukraine; Rule C for territorial facts")
    pre = found(PRE2014, s)
    if pre: out.append(f"PRE-2014? ({', '.join(pre[:2])}) -> check the historical flag, s.2")
    return out

if __name__ == "__main__":
    import sys, os, glob
    import pandas as pd
    ROOT = sys.argv[1]
    assert "--dry-run" in sys.argv, "this script only has a dry run; writing is done by the release script"
    f = os.path.join(ROOT, "coder_review/Jared/jared_TG_A_complete_week1_pairs.xlsx")
    d = pd.read_excel(f, sheet_name="main")
    d["hints"] = [" | ".join(hints(p, s, n)) for p, s, n in zip(d.prev_sentence, d.sentence, d.next_sentence)]
    print(f"rows {len(d)}; rows with >=1 hint {int((d.hints != '').sum())} ({(d.hints != '').mean():.0%}); by stratum:")
    print(d.assign(h=d.hints != "").groupby("stratum").h.mean().round(2).to_string())
    codes = pd.Series([h.split(" (")[0].split(" ->")[0] for hs in d.hints for h in hs.split(" | ") if h])
    print("\nhint counts:\n" + codes.value_counts().to_string())
    print("\n== rows from the Dec batch reviews (known errors)")
    for i in [55, 57, 101, 134, 154, 188, 22, 27, 126, 127, 178, 194, 88, 790]:
        print(f"#{i} {d.at[i,'row_id']}: {str(d.at[i,'sentence'])[:110]}\n     HINTS: {d.at[i,'hints'] or '(none)'}")
    print("\n== random sample of union rows")
    for i, t in d[d.stratum == "union"].sample(10, random_state=123).iterrows():
        print(f"#{i} {t.row_id}: {str(t.sentence)[:110]}\n     HINTS: {t.hints or '(none)'}")
