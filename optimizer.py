"""Rule-based prompt shortener. No LLM call, so it is free, fast and predictable."""
import re
from config import ENCODING

try:
    import tiktoken
    _enc = tiktoken.get_encoding(ENCODING)
except Exception:          # offline or not installed -> rough estimate
    _enc = None


def count_tokens(text: str) -> int:
    if not text:
        return 0
    return len(_enc.encode(text)) if _enc else max(1, round(len(text) / 4))


def exact() -> bool:
    return _enc is not None


NUMS = {"two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
        "seven": "7", "eight": "8", "nine": "9", "ten": "10", "twenty": "20"}

# (pattern, replacement) - safe rules never change meaning
SAFE = [
    (r"\b(can|could|would|will) you (please )?(kindly )?", ""),
    (r"\bi (was wondering|am wondering) (if|whether) (you (can|could)|i can)\s*", ""),
    (r"\bi (would like|want|need) (you )?to\b", ""),
    (r"\b(please|kindly)\b,?", ""),
    (r"\bprovide me with\b", "give"),
    (r"\b(show|give|tell|send) me\b", r"\1"),
    (r"\bin order to\b", "to"),
    (r"\bdue to the fact that\b", "because"),
    (r"\bat this point in time\b", "now"),
    (r"\b(with regard to|with respect to|regarding)\b", "about"),
    (r"\bthe fact that\b", "that"),
    (r"\bas well as\b", "and"),
]
# aggressive rules may drop nuance, user should review
AGGRESSIVE = [
    (r"\b(a|an) (detailed|comprehensive|thorough|in-depth) "
     r"(explanation|description|overview) of\b", ""),
    (r"\b(thanks|thank you)( so much)?( in advance)?\b[.!]?", ""),
    (r"\b(basically|actually|really|very|just|simply)\b", ""),
    (r"\bincluding their names and (individual )?", "with names and "),
    (r"\bwho (have|has) (obtained|scored|got|received)\b", "with"),
]

_PROTECT = re.compile(r'(```.*?```|`[^`]*`|"[^"]*")', re.S)


def _apply(seg: str, rules, numbers: bool) -> str:
    for pat, rep in rules:
        seg = re.sub(pat, rep, seg, flags=re.I)
    if numbers:
        seg = re.sub(r"\b(" + "|".join(NUMS) + r")\b",
                     lambda m: NUMS[m.group(1).lower()], seg, flags=re.I)
    return seg


def optimize(prompt: str, mode: str = "safe") -> str:
    rules = SAFE + (AGGRESSIVE if mode == "aggressive" else [])
    parts = _PROTECT.split(prompt)           # odd indexes = protected text
    parts = [p if i % 2 else _apply(p, rules, True) for i, p in enumerate(parts)]
    out = "".join(parts)
    out = re.sub(r"[ \t]+", " ", out)
    out = re.sub(r"\s+([,.?!;:])", r"\1", out)
    out = re.sub(r"([,;])\s*([.?!])", r"\2", out).strip(" ,;")
    if out and out[0].islower():
        out = out[0].upper() + out[1:]
    if out and out[-1] not in ".?!\"`" and prompt.strip()[-1:] in ".?!":
        out += prompt.strip()[-1]
    return out or prompt


def compare(original: str, optimized: str) -> dict:
    a, b = count_tokens(original), count_tokens(optimized)
    if b >= a:                                # never return a longer prompt
        optimized, b = original, a
    saved = a - b
    return {"optimized": optimized, "original_tokens": a, "optimized_tokens": b,
            "tokens_saved": saved,
            "reduction_pct": round(saved / a * 100, 2) if a else 0.0}
