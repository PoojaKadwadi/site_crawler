"""Spelling and grammar suspects (English). A heuristic, not a proofreader.

Grammar suspects (always on, no download): repeated words ("the the") and a/an before the wrong sound.
Spelling suspects (optional): words not in the MIT-licensed 'an-array-of-english-words' list (installed with the local
tools). Capitalised words (names, brands, sentence starts) are skipped, simple word endings are tried, and the analyzer
treats words unknown on 3+ pages as site vocabulary (brand names, jargon)."""
import json
import os
import re

from .lighthouse import TOOLS_DIR

DICT_PATH = os.path.join(TOOLS_DIR, "node_modules", "an-array-of-english-words", "index.json")
_DICT = {}
OK_REPEATS = {"that", "had", "very", "bye", "ha", "no", "so", "tut", "do", "knock"}
# words starting with a vowel letter but a consonant sound, and the reverse (silent h)
A_EXCEPTIONS = re.compile(r"^(uni|use|usu|uti|eu|ewe|one|once|ufo|uk|us\b|ura|uro|ure|ute)", re.I)
AN_EXCEPTIONS = re.compile(r"^(hour|honest|honou?r|heir|herb\b|x-|mba|seo|faq|sms|html|fbi|llm|mri|nda|rsvp)", re.I)


def dictionary():
    if "words" not in _DICT:
        try:
            with open(DICT_PATH, encoding="utf-8") as fh:
                _DICT["words"] = frozenset(w.lower() for w in json.load(fh))
        except (OSError, ValueError):
            _DICT["words"] = None
    return _DICT["words"]


def _known(w, words):
    if w in words:
        return True
    for suf, rep in (("'s", ""), ("s", ""), ("es", ""), ("ed", ""), ("ed", "e"), ("ing", ""), ("ing", "e"), ("ly", ""), ("ies", "y"),
                     ("ied", "y"), ("er", ""), ("est", ""), ("ness", ""), ("ment", ""), ("ful", ""), ("less", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3 and (w[:-len(suf)] + rep) in words:
            return True
    return False


def check_text(text, lang="", spelling=False):
    text = text or ""
    english = not lang or lang.lower().startswith("en")
    out = {"repeated": [], "articles": [], "unknown_words": {}, "checked": english}
    if not english or not text:
        return out
    for m in re.finditer(r"\b([A-Za-z]{2,})\s+\1\b", text, re.I):
        if m.group(1).lower() not in OK_REPEATS:
            out["repeated"].append(m.group(0)[:40])
    for m in re.finditer(r"\b(a|an)\s+([A-Za-z][\w-]*)", text):
        art, word = m.group(1), m.group(2)
        vowel = word[0].lower() in "aeiou"
        if art == "a" and vowel and not A_EXCEPTIONS.match(word) and not word.isupper():
            out["articles"].append(f"{art} {word}")
        elif art == "an" and not vowel and not AN_EXCEPTIONS.match(word) and not word.isupper():
            out["articles"].append(f"{art} {word}")
    out["repeated"], out["articles"] = out["repeated"][:10], list(dict.fromkeys(out["articles"]))[:10]
    if spelling:
        words = dictionary()
        if words is None:
            out["spelling_unavailable"] = True
            return out
        counts = {}
        for tok in re.findall(r"(?<![\w@./-])([a-z][a-z']{3,24})(?![\w@./-])", text):  # lowercase only: skips names and sentence starts
            w = tok.strip("'").lower()
            if len(w) >= 4 and not _known(w, words):
                counts[w] = counts.get(w, 0) + 1
        out["unknown_words"] = dict(sorted(counts.items(), key=lambda x: -x[1])[:40])
    return out
