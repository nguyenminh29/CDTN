"""Whole-token, issue-family retrieval; never changes NLP or dispatch decisions."""
import re
import unicodedata

STOP = set('toi minh ban chung em anh chi cac co la bi khong duoc voi cua cho va hay khi da dang can mot nhung nay do thi tren trong tai tu ve giup loi may tinh thiet bi yeu cau ho tro xu ly noi demo kiem tra phong van sau truoc lai rat vai xuat hien thao ngay luc canh khac thuong xuyen binh thuong nhan vien hanh chinh ten tim thay in'.split())
GROUPS = {
    'wifi': {'wifi', 'wireless', 'wlan'},
    'printer': {'printer', 'printing', 'print', 'muc', 'toner'},
    'vpn': {'vpn'}, 'lan': {'lan', 'ethernet'},
    'email': {'email', 'outlook', 'outbox', 'mail'},
    'excel': {'excel'}, 'word': {'word'},
}
PHRASES = {'kẹt giấy': 'paperjam', 'in mờ': 'fadedprint', 'hộp mực': 'cartridge',
           'không tìm thấy': 'notfound', 'đăng nhập': 'login'}

def plain(text: str) -> str:
    return ''.join(ch for ch in unicodedata.normalize('NFD', text.casefold())
                   if unicodedata.category(ch) != 'Mn').replace('đ', 'd')

def tokens(text: str) -> tuple[str, ...]:
    text = plain(text)
    text = re.sub(r'\bwi[ -]?fi\b', 'wifi', text)
    text = re.sub(r'\bmay in\b', 'printer', text)
    # Remove complete neutral phrases; do not conflate kết with kẹt.
    text = re.sub(r'\bket noi\b', ' ', text)
    for phrase, tag in PHRASES.items():
        text = text.replace(plain(phrase), ' ' + tag + ' ')
    return tuple(dict.fromkeys(word for word in re.findall(r'[a-z0-9]+', text)
                              if len(word) >= 2 and not word.isdecimal() and word not in STOP))

def keywords(title: str, description: str) -> tuple[str, ...]:
    return tokens(title + ' ' + description)[:16]

def families(terms) -> set[str]:
    values = set(terms)
    return {name for name, markers in GROUPS.items() if values & markers}

def relevance(source, candidate) -> tuple[int, int, int] | None:
    source_terms = set(keywords(source['title'], source['description']))
    title = set(tokens(candidate['title']))
    description = set(tokens(candidate['description']))
    target = title | description
    shared = source_terms & target
    if not shared:
        return None
    source_groups, target_groups = families(source_terms), families(target)
    if source_groups and not source_groups.intersection(target_groups):
        return None
    symptoms = {'paperjam', 'fadedprint', 'notfound', 'login'}
    source_symptoms, target_symptoms = source_terms & symptoms, target & symptoms
    if source_symptoms and target_symptoms and not source_symptoms.intersection(target_symptoms):
        return None
    markers = set().union(*GROUPS.values())
    specific = shared - markers
    # Shared family alone is insufficient for a specific known symptom.
    if source_symptoms and not specific:
        return None
    if not source_groups and len(shared) < 2:
        return None
    same_category = (source.get('category_id') is not None
                     and source.get('category_id') == candidate.get('category_id'))
    same_symptom = bool(source_symptoms & target_symptoms)
    score = 3 * len(shared & title) + len(shared & description)
    return int(same_symptom), int(same_category), score
