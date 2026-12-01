"""Backward-compatible dictionary metadata and non-cascading typo rules."""
import re


class WordDictionary(list):
    def __init__(self, words, typo_rules=None, ignored_words=()):
        super().__init__(words)
        self.typo_rules = dict(typo_rules or {})
        self.ignored_words = {word.casefold() for word in ignored_words}


def validate_typo_rules(pairs, words, defaults):
    normal = {w.casefold() for w in words}
    rules = {}
    for source, target in pairs:
        if not isinstance(source, str) or not isinstance(target, str):
            raise ValueError("오타 규칙은 문자열 쌍이어야 합니다.")
        source, target = source.strip(), target.strip()
        if not source and not target:
            continue
        if not re.fullmatch(r"[A-Za-z]+", source) or not re.fullmatch(r"[A-Za-z]+", target):
            raise ValueError("오타 규칙에는 영문 단어 한 개씩 입력해 주세요.")
        key = source.casefold()
        if key in normal:
            raise ValueError(f"정상 단어는 오타로 등록할 수 없습니다: {source}")
        if key == target.casefold() or key in rules:
            raise ValueError(f"자기 교정 또는 중복 오타입니다: {source}")
        if key in defaults and defaults[key].casefold() != target.casefold():
            raise ValueError(f"기본 오타 규칙과 충돌합니다: {source}")
        rules[key] = target[0].upper() + target[1:]
    combined = {**defaults, **rules}
    for source, target in combined.items():
        if target.casefold() in combined:
            raise ValueError(f"연쇄/순환 오타 규칙은 허용하지 않습니다: {source}")
    return rules
