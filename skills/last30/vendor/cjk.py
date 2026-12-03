from __future__ import annotations

import re
from typing import List

# CJK ideographs + Japanese kana + Korean hangul. The Chinese ideograph block
# (一-鿿) and its extension-A (㐀-䶿) cover the cases we care
# about; kana/hangul are included so mixed-language text degrades gracefully.
_CJK_CHARS = r"㐀-䶿一-鿿豈-﫿぀-ヿ가-힯"
_CJK_RE = re.compile(f"[{_CJK_CHARS}]")
_CJK_RUN_RE = re.compile(f"[{_CJK_CHARS}]+")
_LATIN_RE = re.compile(r"\w+")

# High-frequency Chinese function words that dilute overlap signal, mirroring
# the role of the English STOPWORDS sets in relevance.py / dedupe.py.
CHINESE_STOPWORDS = frozenset(
    {
        "的", "了", "和", "是", "在", "我", "有", "也", "就", "不", "人", "都",
        "一", "一个", "上", "很", "到", "说", "要", "去", "你", "会", "着",
        "没有", "看", "好", "自己", "这", "那", "这个", "那个", "什么", "怎么",
        "为什么", "以及", "或者", "但是", "因为", "所以", "如果", "可以",
        "这样", "那样", "他们", "我们", "你们", "它", "她", "他", "吗", "呢",
        "吧", "啊", "哦", "嗯", "与", "及", "等", "被", "把", "让", "给", "向",
        "还", "再", "又", "从", "对", "为", "以", "之", "其", "中",
    }
)

def has_cjk(text: str) -> bool:
    """True if the text contains any CJK / kana / hangul character."""
    return bool(text) and _CJK_RE.search(text) is not None


def _cjk_tokens(run: str) -> List[str]:
    # Dictionary-free fallback: character bigrams (single char if run length 1).
    if len(run) <= 1:
        return [run] if run else []
    return [run[i:i + 2] for i in range(len(run) - 1)]


def segment(text: str) -> List[str]:
    """Tokenize mixed CJK / Latin text into a flat list of lowercased tokens.

    CJK runs -> character bigrams. Latin runs -> ``\\w+`` words.
    Order is preserved; callers that want a set can wrap the result.
    """
    if not text:
        return []
    text = text.lower()
    if not has_cjk(text):
        return _LATIN_RE.findall(text)

    out: List[str] = []
    pos = 0
    for match in _CJK_RUN_RE.finditer(text):
        if match.start() > pos:
            out.extend(_LATIN_RE.findall(text[pos:match.start()]))
        out.extend(_cjk_tokens(match.group()))
        pos = match.end()
    if pos < len(text):
        out.extend(_LATIN_RE.findall(text[pos:]))
    return out
