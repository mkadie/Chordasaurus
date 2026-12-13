"""ASL autocomplete, test version (T-Rex 2026-12-04: "Add ASL Autocompleting test as a menu option and start
building the software for that"; PLAN "Chords": "one based on ASL: select words, and the words join into phrases
following ASL").

The person picks words in ASL order: ASL gloss, one English word per sign, no articles, no "be", time first,
the question word last, a pronoun often repeated at the end ("TOMORROW STORE I GO", "BOOTH WHERE", "I FINISH
EAT"). Two things are autocompleted:

  english(glosses)   the English sentence the glosses mean, by rules: tense from time signs and FINISH / WILL,
                     do-support for questions and negation, "be" for adjective and place predicates, articles,
                     "to" after motion verbs, agreement, the time phrase moved to the end.
  NextSign           the likely next sign, from n-gram counts over a gloss corpus.

LIMITS, stated plainly: ASL is its own language, with grammar carried by space, movement and the face
(questions, negation, topics, classifiers) that a word list cannot type. This is a bridge for people who think
in ASL order and want English out. It needs checking by Deaf ASL users before anyone relies on it, and the
gloss corpus used to test it so far is model-generated (docs/ASL.md).

Stdlib only, no I/O beyond an optional JSON file of n-gram counts.
"""
import json

PRONOUN_SUBJ = {"i": "I", "me": "I", "you": "you", "he": "he", "him": "he", "she": "she",
                "her": "she", "we": "we", "us": "we", "they": "they", "them": "they", "it": "it"}
OBJ_FORM = {"I": "me", "you": "you", "he": "him", "she": "her", "we": "us", "they": "them", "it": "it"}
PAST_MARK = {"finish", "finished", "already", "yesterday", "ago", "last"}
FUTURE_MARK = {"will", "tomorrow", "later", "soon", "next", "future", "tonight"}
TIME_WORDS = {"yesterday", "tomorrow", "today", "tonight", "now", "later", "soon", "morning", "afternoon",
              "evening", "night", "weekend", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
              "sunday", "week", "month", "year", "ago", "last", "next", "this", "before", "after"}
MARKERS = {"finish", "finished", "will", "future"}          # tense signs that do not appear in the English
WH = {"what", "where", "who", "when", "why", "how", "which"}
NEG = {"not", "don't", "dont", "can't", "cant", "won't", "never-mind", "none"}
MODALS = {"can", "could", "should", "must", "might", "may", "would"}
MOTION = {"go", "come", "walk", "drive", "ride", "run", "travel", "return", "move", "fly", "get", "hurry"}
NO_TO = {"home", "here", "there", "back", "outside", "inside", "upstairs", "downstairs", "away", "out", "in"}
MASS = {"food", "water", "coffee", "tea", "lunch", "breakfast", "dinner", "homework", "music", "money", "time",
        "help", "information", "work", "school", "class", "wifi", "news", "fun", "pizza", "milk", "juice", "art",
        "math", "science", "history", "english", "spanish", "practice", "advice", "stuff", "software", "pain",
        "medicine", "college", "church", "bed", "home", "everyone", "everything", "something", "nothing",
        "anything", "someone", "anyone", "people", "lunchtime", "recess"}
DETERMINERS = {"the", "a", "an", "my", "your", "his", "her", "our", "their", "this", "that", "these", "those",
               "some", "any", "many", "much", "more", "most", "all", "every", "each", "no", "one", "two", "three",
               "four", "five", "another", "other", "its", "few", "several"}
PREPS = {"to", "at", "in", "on", "for", "with", "from", "about", "of", "by", "into", "near", "after", "before",
         "under", "over", "behind", "between", "around", "inside", "outside", "up", "down"}
CONJ = {"and", "but", "or", "because", "so", "if", "then"}
SOCIAL = {"hello", "hi", "bye", "goodbye", "thanks", "thank", "please", "sorry", "yes", "no", "ok", "okay",
          "wow", "cool", "nice", "excuse"}
IRREGULAR_PAST = {
    "be": "was", "go": "went", "eat": "ate", "have": "had", "see": "saw", "come": "came", "make": "made",
    "get": "got", "take": "took", "give": "gave", "know": "knew", "think": "thought", "say": "said", "tell": "told",
    "find": "found", "buy": "bought", "bring": "brought", "feel": "felt", "leave": "left", "meet": "met",
    "pay": "paid", "read": "read", "run": "ran", "sit": "sat", "write": "wrote", "forget": "forgot", "lose": "lost",
    "win": "won", "begin": "began", "drink": "drank", "do": "did", "sleep": "slept", "send": "sent",
    "spend": "spent", "understand": "understood", "wear": "wore", "drive": "drove", "ride": "rode",
    "speak": "spoke", "choose": "chose", "break": "broke", "fall": "fell", "hear": "heard", "hold": "held",
    "keep": "kept", "put": "put", "cut": "cut", "let": "let", "set": "set", "teach": "taught", "catch": "caught",
    "fight": "fought", "build": "built", "sell": "sold", "stand": "stood", "throw": "threw", "grow": "grew",
    "draw": "drew", "fly": "flew", "swim": "swam", "sing": "sang", "wake": "woke", "hurt": "hurt", "cost": "cost",
    "quit": "quit", "shut": "shut", "hit": "hit", "lend": "lent", "mean": "meant", "light": "lit", "lie": "lay",
    "can": "could", "will": "would", "shake": "shook", "steal": "stole", "freeze": "froze", "bite": "bit",
}
COMMON_VERBS = {
    "want", "need", "like", "love", "hate", "go", "come", "eat", "drink", "see", "look", "watch", "help", "have",
    "make", "get", "give", "take", "know", "think", "understand", "feel", "say", "tell", "talk", "ask", "answer",
    "play", "work", "study", "learn", "read", "write", "draw", "sleep", "wait", "stop", "start", "finish", "try",
    "use", "call", "text", "email", "meet", "visit", "buy", "pay", "sell", "find", "lose", "forget", "remember",
    "open", "close", "move", "sit", "stand", "walk", "run", "drive", "ride", "fly", "travel", "leave", "stay",
    "live", "show", "send", "bring", "hear", "listen", "practice", "build", "design", "print", "test", "fix",
    "break", "share", "join", "attend", "register", "charge", "connect", "download", "upload", "print", "draw",
    "hurt", "wear", "wash", "clean", "cook", "swim", "sing", "dance", "laugh", "cry", "worry", "agree", "decide",
    "choose", "plan", "prefer", "enjoy", "explain", "repeat", "spell", "sign", "teach", "follow", "lead",
    "return", "rest", "relax", "hurry", "borrow", "lend", "miss", "win", "graduate", "apply", "save",
    "die", "pick", "put", "turn", "wake", "check", "carry", "push", "pull", "drop", "lose", "change", "order",
    "happen", "mean", "sound", "seem", "look", "keep", "let", "bring", "hold", "fall", "pass", "fail", "cost",
}
INV_PAST = {v: k for k, v in IRREGULAR_PAST.items() if k not in ("can", "will", "be")}
MATRIX_LAST = {"need", "want", "like", "can", "must", "should", "will"}   # ASL often signs these last
NOUNISH = {"help", "break", "rest", "nap", "hug", "drink", "ride", "snack", "question"}
INTENSIFIERS = {"very", "really", "so", "too", "pretty", "super"}
ADVERBS = INTENSIFIERS | {"still", "maybe", "also", "just", "again", "always", "never", "sometimes", "often",
                          "already", "almost", "only", "even", "probably", "definitely", "together", "fast", "slow",
                          "slowly", "quickly", "well", "anymore", "yet", "soon", "first"}
TIME_AT = {"noon", "midnight"}
LEAD_SOCIAL = {"please", "hello", "hi", "hey", "yes", "no", "okay", "ok", "sorry", "oh", "well", "wow"}
NO_ARTICLE = {"mom", "dad", "grandma", "grandpa", "mommy", "daddy", "everybody", "somebody", "nobody", "today",
              "god", "santa", "it", "lunch", "dinner"}
ADJ_HINT = ("ful", "less", "ous", "ive", "able", "ible", "ic", "ish")   # not -y / -al: party, city, animal
COMMON_ADJ = {"happy", "sad", "tired", "hungry", "thirsty", "sick", "fine", "good", "bad", "great", "busy", "ready",
              "late", "early", "sorry", "angry", "mad", "scared", "excited", "bored", "cold", "hot", "big", "small",
              "new", "old", "fast", "slow", "easy", "hard", "fun", "funny", "nice", "cool", "free", "open", "closed",
              "far", "near", "lost", "done", "full", "right", "wrong", "important", "interesting", "expensive",
              "cheap", "beautiful", "loud", "quiet", "nervous", "confused", "stressed", "awesome", "favorite",
              "here", "there", "okay", "ok", "available", "possible", "sure", "worried", "upset", "excellent"}
SUBJ_FORMS = {"i", "you", "he", "she", "we", "they", "it"}
TO_VERBS = {"want", "need", "like", "love", "hate", "try", "plan", "hope", "decide", "forget", "remember", "learn",
            "start", "begin", "have", "prefer", "agree", "promise", "wait", "ask"}
EXPERIENCER = {"want", "need", "like", "love", "hate", "have", "prefer", "enjoy", "know", "understand", "think",
               "remember", "forget", "see", "hear", "feel"}
PHRASES = {"thank you": "thank you", "thank": "thank you", "thanks": "thanks", "excuse me": "excuse me",
           "nice meet you": "nice to meet you", "nice meet": "nice to meet you", "see you later": "see you later",
           "see you": "see you", "good morning": "good morning", "good night": "good night", "how you": "how are you",
           "you okay": "are you okay", "you ok": "are you okay", "my name": "my name is", "me too": "me too",
           "not now": "not now", "good point": "good point", "sure why not": "sure, why not", "see you": "see you",
           "see you tomorrow": "see you tomorrow", "see you later": "see you later", "no problem": "no problem",
           "me neither": "me neither", "not for me": "not for me", "fine with me": "fine with me",
           "good idea": "good idea", "of course": "of course", "never mind": "never mind", "same here": "same here",
           "excuse me": "excuse me", "bye": "bye", "goodbye": "goodbye"}
OBJ_ONLY = {"me", "him", "us", "them"}
DEMONSTRATIVES = {"that", "this", "these", "those"}
NOUN_PLURAL_OK = {"bus", "class", "glass", "boss", "gas", "address", "business", "process", "campus", "plus",
                  "this", "yes", "kiss", "dress", "chess", "access", "series", "news", "is", "was", "us", "always"}


def _past(v):
    if "_" in v:
        a, b = v.split("_", 1)
        return _past(a) + "_" + b
    if v in IRREGULAR_PAST:
        return IRREGULAR_PAST[v]
    if v.endswith("e"):
        return v + "d"
    if v.endswith("y") and len(v) > 2 and v[-2] not in "aeiou":
        return v[:-1] + "ied"
    if (len(v) >= 3 and v[-1] not in "aeiouwxy" and v[-2] in "aeiou" and v[-3] not in "aeiou" and len(v) <= 4):
        return v + v[-1] + "ed"                             # stop -> stopped, plan -> planned (short words only)
    return v + "ed"


def _third(v):
    if "_" in v:
        a, b = v.split("_", 1)
        return _third(a) + "_" + b
    if v == "have":
        return "has"
    if v in ("do", "go"):
        return v + "es"
    if v.endswith(("s", "sh", "ch", "x", "z")):
        return v + "es"
    if v.endswith("y") and len(v) > 2 and v[-2] not in "aeiou":
        return v[:-1] + "ies"
    return v + "s"


class Lexicon:
    """Part of speech per word: from a word tree's top-level shelf when given (Actions = verb, Describing =
    adjective, People / Things / Needs / topics = noun, Little words = function), then the built-in lists."""

    SHELF_POS = {"actions": "verb", "describing": "adj", "people": "noun", "needs": "noun",
                 "things": "noun", "things, places and time": "noun", "things and places": "noun",
                 "my topics": "noun", "school": "noun", "interests": "noun", "time": "time",
                 "little words": "func"}

    def __init__(self, pos=None, base=None):
        self.pos = dict(pos or {})                         # from a tree: coarse, by shelf
        self.base = dict(base or {})                       # from pos.json: per word (model-tagged, unverified)

    @classmethod
    def default(cls, tree_json=None, pos_json=None):
        import os
        here = os.path.dirname(os.path.abspath(__file__))
        base = {}
        path = pos_json or os.path.join(here, "pos.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                base = json.load(f)
        lex = cls.from_tree_json(tree_json) if tree_json else cls()
        lex.base = base
        return lex

    @classmethod
    def from_tree_json(cls, data):
        top, pos = {}, {}
        for n in data["nodes"]:
            parts = n["path"].split("-")
            if n["depth"] == 1:
                top[parts[0]] = cls.SHELF_POS.get(n["label"].lower())
        for n in data["nodes"]:
            w = (n.get("text") or "").strip().lower()
            p = top.get(n["path"].split("-")[0])
            if w and " " not in w and p and w not in pos and n["depth"] > 2:
                pos[w] = p
        return cls(pos)

    def tag(self, w):
        if w in PRONOUN_SUBJ:
            return "pron"
        if w in WH:
            return "wh"
        if w in TIME_WORDS:
            return "time"
        if w in NEG:
            return "neg"
        if w in MODALS:
            return "modal"
        if w in DETERMINERS or w == "her's":
            return "det"
        if w in PREPS:
            return "prep"
        if w in CONJ:
            return "conj"
        if w in ADVERBS and w not in TIME_WORDS:
            return "adv"
        if w in COMMON_VERBS or ("_" in w and w.split("_")[0] in COMMON_VERBS):
            return "verb"
        if w in COMMON_ADJ:
            return "adj"
        b = self.base.get(w)
        if b in ("noun", "verb", "adj", "adv", "time", "social", "det", "prep", "conj"):
            return b
        if w in INV_PAST:
            return "verb"
        p = self.pos.get(w)
        if p in ("verb", "adj", "noun", "time"):
            return p
        if w in SOCIAL:
            return "social"
        if p == "func":
            return "func"
        if w.endswith(ADJ_HINT) and len(w) > 4:
            return "adj"
        return "noun"


def _article(noun, prev_tag):
    if prev_tag in ("det", "pron_poss") or noun in MASS or noun in NO_ARTICLE:
        return ""
    if noun.endswith("s") and noun not in NOUN_PLURAL_OK:
        return ""
    if noun[:1].isdigit():
        return ""
    return "the "


def english(glosses, lex=None):
    """ASL-order glosses (a list of words; "?" / "!" allowed) -> one English sentence."""
    lex = lex or Lexicon()
    toks = []
    for g in glosses:
        for t in (g or "").strip().lower().split():
            parts = t.split("-")
            if len(parts) == 2 and parts[0] in COMMON_VERBS and parts[1] in PREPS | {"up", "out", "off", "back"}:
                toks.append(parts[0] + "_" + parts[1])            # LOOK-FOR: one verb with its particle
            else:
                toks += [x for x in parts if x]
    # English leftovers a person may also pick (IS, THE, -ING): tolerated, not needed
    was = any(t in ("was", "were") for t in toks)
    toks = [t for t in toks if t not in ("am", "is", "are", "be", "was", "were", "a", "an", "the")]
    for i, t in enumerate(toks):
        if t.endswith("ing") and len(t) > 5:
            for b in (t[:-3], t[:-3] + "e", t[:-4]):
                if b in COMMON_VERBS:
                    toks[i] = b; break
    if was:
        toks.append("finish") if not any(t in PAST_MARK for t in toks) else None
    question = "?" in toks
    exclaim = "!" in toks
    toks = [t for t in toks if t not in ("?", "!", ".", ",")]
    if not toks:
        return ""
    lead = []                                                  # PLEASE / YES / NO said first, then the rest
    while len(toks) > 1 and toks[0] in LEAD_SOCIAL and " ".join(toks) not in PHRASES:
        lead.append(toks.pop(0))
    if lead:
        body = english(toks + (["?"] if question else []) + (["!"] if exclaim else []), lex)
        sep = " " if lead == ["please"] else ", "
        first = body[:1].lower() + body[1:] if not body.startswith("I ") and not body.startswith("I'") else body
        return lead[0][:1].upper() + " ".join(lead)[1:] + sep + first
    joined = " ".join(toks)
    if len(toks) >= 3 and toks[:2] == ["thank", "you"] and lex.tag(toks[2]) == "verb":
        v = toks[2]
        ing = (v[:-1] if v.endswith("e") and not v.endswith("ee") else v) + "ing"
        return _finish("thank you for " + " ".join([ing] + toks[3:]), question, exclaim)
    if joined in PHRASES:
        return _finish(PHRASES[joined], question or joined in ("how you", "you okay", "you ok"), exclaim)
    if all(lex.tag(t) == "social" for t in toks):                      # hello, thank you, yes ...
        s = " ".join(toks)
        s = s.replace("thank you", "thank you").replace("thank", "thank you") if "thank" in toks and "you" not in toks else s
        return _finish(s, question, exclaim)

    tense = "present"
    past_form = False
    for i, t in enumerate(toks):                               # LOST -> lose (past), WALKED -> walk (past)
        if t in INV_PAST and t not in ("read", "put", "cut", "let", "set", "hurt", "cost", "quit", "shut", "hit"):
            toks[i], past_form = INV_PAST[t], True
        elif t.endswith("ed") and len(t) > 4 and lex.tag(t) != "adj":
            for b in (t[:-2], t[:-1], t[:-3]):
                if b in COMMON_VERBS:
                    toks[i], past_form = b, True; break
    # ASL puts NEED / WANT / CAN last: I HELP NEED -> I NEED HELP
    if len(toks) >= 3 and toks[-1] in MATRIX_LAST:
        m = toks.pop()
        j = next((i for i, t in enumerate(toks) if lex.tag(t) not in ("pron", "time", "det")), len(toks))
        toks.insert(j, m)
    # a preposition left at the end goes before its noun (ROBOT ABOUT -> ABOUT ROBOT)
    if len(toks) >= 2 and lex.tag(toks[-1]) == "prep" and lex.tag(toks[-2]) == "noun":
        toks[-1], toks[-2] = toks[-2], toks[-1]
    # NICE VERY -> VERY NICE
    for i in range(1, len(toks)):
        if toks[i] in INTENSIFIERS and lex.tag(toks[i - 1]) == "adj":
            toks[i - 1], toks[i] = toks[i], toks[i - 1]
    there = False
    if "exist" in toks:                                        # PARTY EXIST -> there is a party
        toks.remove("exist"); there = True
    at_time = [t for t in toks if t in TIME_AT]
    toks = [t for t in toks if t not in TIME_AT]
    if not toks:
        toks = at_time; at_time = []
    # FINISH is the past marker when another verb follows it; alone it is the verb "finish" (past)
    fin = next((i for i, t in enumerate(toks) if t in ("finish", "finished")), None)
    finish_is_verb = fin is not None and not any(lex.tag(t) == "verb" and t not in ("finish", "finished")
                                                 for t in toks)
    if finish_is_verb:
        toks[fin] = "finish"
    if any(t in PAST_MARK for t in toks) or past_form:
        tense = "past"
    elif any(t in FUTURE_MARK for t in toks):
        tense = "future"
    neg = any(t in NEG for t in toks)
    wh = next((t for t in toks if t in WH), None)
    # time phrase: time words (with "last" / "next" / "this" kept together), said at the end in English
    no_time = " ".join(t for t in toks if lex.tag(t) != "time")
    if no_time in PHRASES and no_time != joined:
        return _finish(PHRASES[no_time] + " " + " ".join(t for t in toks if lex.tag(t) == "time"), question, exclaim)
    if wh == "which" and len(toks) == 2:                       # WAY WHICH -> Which way?
        return _finish("which " + next(t for t in toks if t != "which"), True, exclaim)
    time_words, rest = [], []
    for i, t in enumerate(toks):
        if (t in MARKERS and not (finish_is_verb and i == fin)) or t in NEG or t == wh:
            continue
        if lex.tag(t) == "time" and t not in ("before", "after"):
            time_words.append(t)
        else:
            rest.append(t)
    time_words = time_words + ["at " + t for t in at_time]
    modal = next((t for t in rest if lex.tag(t) == "modal"), None)
    if modal:
        rest.remove(modal)
    if not wh and not question and not there and rest and not any(
            lex.tag(t) in ("verb", "pron", "noun", "modal") for t in rest) and not modal:
        return _finish(" ".join(rest + time_words), False, exclaim)     # CORRECT / MAYBE LATER / OKAY

    # subject: the first pronoun; a repeated pronoun at the end (ASL pronoun copy) is dropped
    # subject: a pronoun before the verb, or a subject-form pronoun at the very end (ASL puts or repeats it
    # there); object forms after the verb (HELP ME) stay objects. A repeated final pronoun is dropped.
    # "her" before a noun is the possessive (HER NAME WHAT): a determiner, not a pronoun
    rest = ["her's" if t == "her" and i + 1 < len(rest) and lex.tag(rest[i + 1]) == "noun" else t
            for i, t in enumerate(rest)]
    first_verb = next((i for i, t in enumerate(rest) if lex.tag(t) == "verb"), len(rest))
    pron_idx = [i for i, t in enumerate(rest) if lex.tag(t) == "pron"]
    subj_i = next((i for i in pron_idx if i < first_verb), None)
    if (subj_i is None and pron_idx and pron_idx[-1] == len(rest) - 1 and rest[-1] in SUBJ_FORMS
            and not (rest[-1] == "you" and len(rest) >= 2 and lex.tag(rest[-2]) == "verb")):
        subj_i = pron_idx[-1]                                   # STORE GO I; but SEE YOU: "you" is the object
    if subj_i is None and first_verb < len(rest) and first_verb >= 1 and rest[first_verb - 1] in DEMONSTRATIVES             and (first_verb == 1 or lex.tag(rest[first_verb - 2]) != "noun"):
        subject = rest.pop(first_verb - 1)                      # THAT MAKE SENSE
        first_verb -= 1
        pron_idx = [i for i, t in enumerate(rest) if lex.tag(t) == "pron"]
        subj_i = None
    else:
        subject = None
    if subj_i is not None:
        subject = PRONOUN_SUBJ[rest[subj_i]]
        drop = {subj_i}
        last = len(rest) - 1
        if last != subj_i and last in pron_idx and PRONOUN_SUBJ[rest[last]] == subject:
            drop.add(last)
        rest = [t for i, t in enumerate(rest) if i not in drop]
    verb_i = next((i for i, t in enumerate(rest) if lex.tag(t) == "verb"), None)
    imperative = False
    who_subject = wh == "who" and subject is None
    if subject is None and not who_subject:
        before = [t for t in rest[:verb_i] if lex.tag(t) == "noun"] if verb_i else []
        if verb_i == 0 and wh is None and not question:
            imperative = True                                   # HELP ME, WAIT, LOOK THERE
        elif verb_i is not None and before and rest[verb_i] not in EXPERIENCER:
            j = rest.index(before[0])                           # PRESENTATION START WHEN, MY PHONE DIE
            det = rest[j - 1] if j and lex.tag(rest[j - 1]) == "det" else None
            subject = (det + " " if det else _article(before[0], None)) + before[0]
            del rest[j - (1 if det else 0):j + 1]
            verb_i = rest.index(next(t for t in rest if lex.tag(t) == "verb"))
        elif verb_i is not None:
            subject = "I"                                       # ASL drops "I" when the signer is the subject
    verb = rest.pop(verb_i) if verb_i is not None else None
    # object pronouns after the verb ("help me", "tell you")
    comp = []
    prev = None
    tags = [lex.tag(t) for t in rest]
    np_start = set()                                         # index where a noun phrase [adj* noun+] starts
    i = 0
    while i < len(rest):
        if tags[i] in ("adj", "noun"):
            j = i
            while j < len(rest) and tags[j] == "adj":
                j += 1
            if j < len(rest) and tags[j] == "noun":
                np_start.add(i)
                while j < len(rest) and tags[j] == "noun":
                    j += 1
                for k in range(i + 1, j):
                    tags[k] = "np_in"                        # inside a noun phrase: no article of its own
                i = j
                continue
        i += 1
    for idx, t in enumerate(rest):
        tg = lex.tag(t)
        if idx in np_start:
            j = idx
            while j + 1 < len(rest) and tags[j + 1] == "np_in":
                j += 1
            head = rest[j]
            if verb in MOTION and head not in NO_TO and prev not in ("prep", "det") and not comp:
                comp.append("to"); prev = "prep"
            art = _article(head, prev) if lex.tag(head) == "noun" else ""
            comp.append(art + t); prev = tg
            continue
        if tags[idx] == "np_in":
            comp.append(t); prev = tg
            continue
        if tg == "pron":
            comp.append(OBJ_FORM[PRONOUN_SUBJ[t]]); prev = "pron"
            continue
        if tg == "verb":
            nounish = t in NOUNISH and t == rest[-1] and verb in ("need", "want", "like")
            comp.append(("to " if verb in TO_VERBS and prev != "verb" and not nounish else "") + t); prev = tg
            continue
        if tg == "noun":
            if verb in MOTION and t not in NO_TO and prev not in ("prep", "det") and not comp:
                comp.append("to")
                prev = "prep"
            comp.append(_article(t, prev) + t)
        else:
            comp.append(t)
        prev = tg
    third = subject in ("he", "she", "it") or (subject is None and not imperative)

    if verb is None and not modal and there:                    # PARTY EXIST ?: Is there a party?
        np = [c.replace("the ", "a ", 1) if c.startswith("the ") else c for c in comp]
        plural = bool(np) and np[0].endswith("s") and np[0].split()[-1] not in NOUN_PLURAL_OK
        be = {"past": "were" if plural else "was", "future": "will be"}.get(tense, "are" if plural else "is")
        if neg:
            be = {"will be": "will not be"}.get(be, be + " not") if be != "will be" else "won't be"
        if wh:
            words = [wh, be, "there"] + np
        elif question:
            words = [be.split()[0], "there"] + be.split()[1:] + np
        else:
            words = ["there", be] + np
        return _finish(" ".join(words + time_words), question or bool(wh), exclaim)

    if verb is None and not modal:                              # BOOTH WHERE / I TIRED / MEETING TOMORROW
        subj_np = subject
        if subj_np is None and comp:
            subj_np = comp.pop(0)
            if subj_np in DETERMINERS | {"her's"} and comp:
                subj_np = subj_np + " " + comp.pop(0).replace("the ", "", 1)
            if subj_np.startswith("to "):
                subj_np = subj_np[3:]
            third = not (subj_np.endswith("s") and subj_np.split()[-1] not in NOUN_PLURAL_OK)
        subj_np = subj_np or "it"
        be = {"past": "were" if subj_np in ("you", "we", "they") or not third and subj_np != "I" else "was",
              "future": "will be"}.get(tense, "am" if subj_np == "I" else "is" if third else "are")
        if neg:
            be = {"will be": "will not be"}.get(be, be + " not")
        if comp and comp[0].startswith("the ") and subject in PRONOUN_SUBJ.values() and not wh:
            n = comp[0][4:]
            comp[0] = ("an " if n[:1] in "aeiou" else "a ") + n         # I STUDENT -> I am a student
        if wh:
            words = [wh, be, subj_np] + comp if wh != "who" or comp else [wh, be, subj_np]
        elif question:
            words = [be, subj_np] + comp
        else:
            words = [subj_np, be] + comp
        return _finish(" ".join(words + time_words), question or bool(wh), exclaim)

    # a verb (or a modal) is present
    base = verb or ""
    if imperative:
        words = (["don't"] if neg else []) + ([base] if base else []) + comp
        return _finish(" ".join(words + time_words), question, exclaim)
    subj = subject or "it"
    third = subj in ("he", "she", "it") or (subj not in PRONOUN_SUBJ.values() and not (
        subj.endswith("s") and subj.split()[-1] not in NOUN_PLURAL_OK))
    if finish_is_verb and tense == "present":
        tense = "past"
    if who_subject:
        third = True
    if modal:
        aux, main = modal + (" not" if neg else ""), base
        if neg and modal == "can":
            aux = "can't"
    elif tense == "future":
        aux, main = "won't" if neg else "will", base
    elif tense == "past":
        aux, main = ("didn't", base) if neg else (None, _past(base))
    else:
        if neg:
            aux, main = ("doesn't" if third else "don't"), base
        else:
            aux, main = None, (_third(base) if third else base)
    if wh or question:
        if aux is None:                                          # do-support
            aux, main = ({"past": "did"}.get(tense, "does" if third else "do")), base
        if who_subject:
            main = {"past": _past(base), "future": "will " + base}.get(tense, _third(base))
            words = [wh] + ([aux] if neg else []) + [main if not neg else base] + comp
        else:
            head = [wh] if wh else []
            if aux.endswith("n't") or " not" in aux:
                words = head + [aux, subj, main] + comp
            else:
                words = head + [aux, subj, main] + comp
    else:
        words = [subj] + ([aux] if aux else []) + ([main] if main else []) + comp
    return _finish(" ".join(w for w in words + time_words if w), question or bool(wh), exclaim)


def _finish(s, question, exclaim):
    s = " ".join(s.replace("her's", "her").replace("_", " ").split())
    s = " ".join("I" if w == "i" else w for w in s.split(" "))
    if not s:
        return ""
    s = s[0].upper() + s[1:]
    return s + ("?" if question else "!" if exclaim else ".")


class NextSign:
    """Next-sign prediction from trigram / bigram / unigram counts over gloss sequences."""

    def __init__(self, counts=None):
        self.c = counts or {"1": {}, "2": {}, "3": {}}

    @classmethod
    def train(cls, sequences):
        c = {"1": {}, "2": {}, "3": {}}
        for seq in sequences:
            s = ["<s>", "<s>"] + [t.lower() for t in seq]
            for i in range(2, len(s)):
                w = s[i]
                c["1"][w] = c["1"].get(w, 0) + 1
                d2 = c["2"].setdefault(s[i - 1], {}); d2[w] = d2.get(w, 0) + 1
                d3 = c["3"].setdefault(s[i - 2] + " " + s[i - 1], {}); d3[w] = d3.get(w, 0) + 1
        return cls(c)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.c, f)

    def predict(self, glosses, n=3, vocab=None):
        s = ["<s>", "<s>"] + [t.lower() for t in glosses]
        score = {}
        for order, ctx, wt in (("3", s[-2] + " " + s[-1], 4.0), ("2", s[-1], 2.0)):
            d = self.c[order].get(ctx, {})
            tot = sum(d.values())
            for w, k in d.items():
                score[w] = score.get(w, 0.0) + wt * k / tot
        tot = sum(self.c["1"].values()) or 1
        for w, k in self.c["1"].items():
            score[w] = score.get(w, 0.0) + 0.1 * k / tot
        out = [w for w, _ in sorted(score.items(), key=lambda x: -x[1])
               if w not in glosses[-1:] and (vocab is None or w in vocab)]
        return out[:n]
