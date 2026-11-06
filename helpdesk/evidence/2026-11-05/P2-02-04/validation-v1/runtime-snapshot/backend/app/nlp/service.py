"""Standalone analysis -> policy -> information gate; max-reference baseline."""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import json

from app.core.config import APP_ROOT
from app.schemas.configuration import load_configuration
from app.schemas.contracts import AnalysisRequest, AnalysisResult, RequiredSkill, VersionMetadata
from app.schemas.enums import Category, Reason, RequirementSource
from app.schemas.nlp import PipelineResult, Thresholds
from .encoder import LocalMiniLMEncoder, MODEL_ID, MODEL_REVISION
from .policy import apply_policy, evaluate_gate
from .preprocess import PREPROCESS_VERSION, TEMPLATE_VERSION, render
from .ranking import digest_file, reference_embeddings, rank_categories
from .rules import RuleEngine


@dataclass(frozen=True)
class Features:
    request: AnalysisRequest
    text: str
    token_count: int
    ranking: tuple
    flags: tuple
    urgency_suggestion: object
    evidence: dict


class NLPService:
    def __init__(self, *, config_dir=APP_ROOT / 'configs', cache_dir=APP_ROOT / '.local/nlp-references',
                 encoder=None, thresholds=None, clock=None):
        self.taxonomy, self.policy = load_configuration(Path(config_dir))
        self.encoder = encoder if encoder is not None else LocalMiniLMEncoder()
        self.rules = RuleEngine(Path(config_dir) / 'nlp-rules-v1.json', self.taxonomy, self.policy)
        self.references, self.embeddings, self.cache_info = reference_embeddings(
            self.encoder, Path(config_dir) / 'references-v1.json', Path(cache_dir))
        if self.references['taxonomy_version'] != self.taxonomy.version:
            raise ValueError('Reference taxonomy mismatch')
        self.versions = VersionMetadata(model_id=MODEL_ID, model_revision=MODEL_REVISION,
            reference_version=self.references['version'], rule_version=self.rules.data['version'],
            taxonomy_version=self.taxonomy.version, preprocess_version=PREPROCESS_VERSION,
            template_version=TEMPLATE_VERSION)
        candidate = Path(config_dir) / 'nlp-candidate-v1.json'
        if thresholds is None:
            if not candidate.exists():
                raise ValueError('An explicit development threshold or validated candidate is required')
            selected = json.loads(candidate.read_text(encoding='utf-8'))
            if selected['versions'] != self.versions.model_dump(mode='json'):
                raise ValueError('Candidate version metadata mismatch')
            if any(digest_file(APP_ROOT / name) != value for name, value in selected['runtime_hashes'].items()):
                raise ValueError('Candidate runtime/config hash mismatch; rerun validation')
            thresholds = Thresholds(**selected['thresholds'])
        self.thresholds = thresholds
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def features(self, request: AnalysisRequest) -> Features:
        if request.versions != self.versions:
            raise ValueError('Analysis request versions differ from loaded configuration')
        text = render(request.title, request.description)
        flags, urgency, evidence = self.rules.signals(text, request.impact, request.urgency_reported)
        try:
            tokens = self.encoder.token_count(text)
        except (RuntimeError, ValueError):
            flags.append(Reason.NLP_ERROR)
            return Features(request, text, 0, (), tuple(sorted(set(flags))), urgency, evidence)
        ranking = ()
        if tokens > self.encoder.max_seq_length:
            flags.append(Reason.TEXT_TOO_LONG)
        else:
            try:
                vector = self.encoder.encode([text])[0]
                ranking = rank_categories(vector, self.references['references'], self.embeddings)
            except (RuntimeError, ValueError):
                flags.append(Reason.NLP_ERROR)
        return Features(request, text, tokens, ranking, tuple(sorted(set(flags))), urgency, evidence)

    def analyze_features(self, features: Features, thresholds: Thresholds | None = None):
        thresholds = thresholds or self.thresholds
        ranking = features.ranking
        flags = set(features.flags)
        score = ranking[0].score if ranking else None
        margin = ranking[0].score - ranking[1].score if len(ranking) >= 2 else None
        if score is None or score < thresholds.tau_score:
            flags.add(Reason.LOW_SCORE)
        if margin is None or margin < thresholds.tau_margin:
            flags.add(Reason.LOW_MARGIN)
        fallback = {Reason.LOW_SCORE, Reason.LOW_MARGIN, Reason.OTHER, Reason.AMBIGUOUS,
                    Reason.POSSIBLE_MULTI_ISSUE, Reason.NLP_ERROR, Reason.TEXT_TOO_LONG}
        category = Category.OTHER if flags & fallback else ranking[0].code
        if category == Category.OTHER:
            flags.add(Reason.OTHER)
        skills, tasks = {}, []
        if category != Category.OTHER:
            matches = self.rules.tasks(features.text, category, self.policy)
            if not matches:
                tasks = [self.policy.category_defaults[category]]
                matches = [(tasks[0], ())]
            else:
                tasks = list(dict.fromkeys(task for task, _ in matches))
                if len(tasks) > 1:
                    flags.add(Reason.AMBIGUOUS)
            for task, spans in matches:
                for requirement in self.policy.tasks[task].required_skills:
                    skill = RequiredSkill(**{**requirement.model_dump(),
                        'source': RequirementSource.RULE if spans else RequirementSource.CATEGORY_POLICY,
                        'evidence': spans[0] if spans else None})
                    skills[skill.skill_id] = skill
        reasons = tuple(sorted(flags))
        result = AnalysisResult(ticket_id=features.request.ticket_id,
            input_revision=features.request.input_revision, category=category,
            category_ranking=ranking, classification_score=score, margin=margin,
            required_skills=tuple(skills[k] for k in sorted(skills)),
            urgency_suggestion=features.urgency_suggestion, flags=reasons,
            review_required=bool(reasons), review_reasons=reasons,
            versions=self.versions, analyzed_at=self.clock())
        return result, tuple(tasks)

    def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        return self.analyze_features(self.features(request))[0]

    def run_features(self, features, *, created_at, row_version=1, existing_due_at=None, thresholds=None):
        analysis, tasks = self.analyze_features(features, thresholds)
        policy_result = apply_policy(features.request, analysis, tasks, self.policy,
            created_at=created_at, row_version=row_version, existing_due_at=existing_due_at)
        gate = evaluate_gate(analysis, policy_result.effective_data, self.policy)
        return PipelineResult(analysis=analysis, policy_result=policy_result, gate=gate,
                              token_count=features.token_count, signal_evidence=features.evidence,
                              thresholds=thresholds or self.thresholds)

    def run(self, request, *, created_at, row_version=1, existing_due_at=None):
        return self.run_features(self.features(request), created_at=created_at,
                                 row_version=row_version, existing_due_at=existing_due_at)
