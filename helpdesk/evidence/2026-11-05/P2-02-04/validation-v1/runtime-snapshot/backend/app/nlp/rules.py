"""Small, auditable regex rules authored from dev and the agreed policy only."""
import json
import re
from pathlib import Path

from app.schemas.contracts import UrgencySuggestion
from app.schemas.enums import Level, Reason
from .preprocess import clauses


def evidence(text: str, patterns: list[str], exclude: list[str] = ()) -> tuple[str, ...]:
    return tuple(c for c in clauses(text)
                 if any(re.search(p, c, re.I) for p in patterns)
                 and not any(re.search(p, c, re.I) for p in exclude))


class RuleEngine:
    def __init__(self, path: Path, taxonomy, policy):
        self.data = json.loads(path.read_text(encoding='utf-8'))
        if self.data['source_split'] != 'dev' or self.data['taxonomy_version'] != taxonomy.version:
            raise ValueError('Rule provenance/taxonomy mismatch')
        catalog = {s.code: s.id for s in taxonomy.skills}
        for rule in self.data['tasks']:
            if rule['task'] not in policy.tasks:
                raise ValueError('Unknown task in skill rule')
            task = policy.tasks[rule['task']]
            if any(catalog.get(s.code) != s.skill_id for s in task.required_skills):
                raise ValueError('Unknown catalog skill in task policy')
        for section in self.data['tasks'] + list(self.data['signals'].values()):
            for pattern in section['patterns'] + section.get('exclude', []):
                re.compile(pattern, re.I)

    def signals(self, text, impact, urgency):
        found = {name: evidence(text, row['patterns'], row.get('exclude', []))
                 for name, row in self.data['signals'].items()}
        flags = []
        for name, reason in [('out_of_scope', Reason.OTHER), ('ambiguous', Reason.AMBIGUOUS),
                             ('incomplete', Reason.INCOMPLETE_INFO), ('multi_issue', Reason.POSSIBLE_MULTI_ISSUE)]:
            if found[name]:
                flags.append(reason)
        if impact is None or urgency is None:
            flags.append(Reason.INCOMPLETE_INFO)
        critical = bool(found['critical']) or impact == urgency == Level.HIGH
        if critical:
            flags.append(Reason.CRITICAL)
        suggestion = None
        if found['urgency_low'] and found['urgency_high']:
            flags.append(Reason.URGENCY_CONFLICT)
        elif found['urgency_low']:
            suggestion = UrgencySuggestion(value=Level.LOW, evidence=found['urgency_low'][0])
        elif found['urgency_high']:
            suggestion = UrgencySuggestion(value=Level.HIGH, evidence=found['urgency_high'][0])
        if suggestion and urgency and {suggestion.value, urgency} == {Level.LOW, Level.HIGH}:
            flags.append(Reason.URGENCY_CONFLICT)
        return flags, suggestion, {k: v for k, v in found.items() if v}

    def tasks(self, text, category, policy):
        matches = [(rule['task'], evidence(text, rule['patterns'], rule.get('exclude', [])))
                   for rule in self.data['tasks'] if policy.tasks[rule['task']].category == category]
        return [(task, spans) for task, spans in matches if spans]
