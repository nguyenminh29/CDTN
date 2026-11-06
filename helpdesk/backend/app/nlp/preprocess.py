"""Versioned title/description input only; preserve accents, negation and codes."""
import re
import unicodedata

PREPROCESS_VERSION = 'nfc-whitespace-v1'
TEMPLATE_VERSION = 'title-description-v1'


def normalize(text: str) -> str:
    return ' '.join(unicodedata.normalize('NFC', text).split())


def render(title: str, description: str) -> str:
    return f'Tiêu đề: {normalize(title)}\nMô tả: {normalize(description)}'


def clauses(text: str) -> list[str]:
    return [s.strip() for s in re.split(r'[;.!?\n]+|\bnhưng\b', text, flags=re.I) if s.strip()]
