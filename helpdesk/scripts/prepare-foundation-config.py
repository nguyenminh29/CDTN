"""P0-04/05 construction only: JSON schemas, configuration and synthetic resource seed."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.schemas import contracts, dataset, enums, configuration
from app.schemas.contracts import Contract, TechnicianResource
from app.schemas.configuration import load_configuration
from foundation_common import ROOT, write_artifact


def main():
    skill_codes = list(enums.SkillCode)
    skill_ids = {s.value: i + 1 for i, s in enumerate(skill_codes)}
    groups = {
        'NETWORK': ['NET_BASIC', 'LAN_TCPIP', 'WIFI_VPN', 'DNS_CONNECTIVITY'],
        'HARDWARE': ['PC_HARDWARE', 'PRINTER_SUPPORT'],
        'SOFTWARE': ['OS_SUPPORT', 'APP_SUPPORT'],
        'ACCOUNT_ACCESS': ['IDENTITY_ACCESS', 'PERMISSION_SUPPORT'],
        'EMAIL_COLLAB': ['EMAIL_SUPPORT', 'COLLAB_SUPPORT'], 'OTHER': [],
    }
    taxonomy = {'version': 'taxonomy-v1', 'source': 'prototype_from_doc01_section4',
                'categories': [{'id': i + 1, 'code': c, 'skills': s} for i, (c, s) in enumerate(groups.items())],
                'skills': [{'id': skill_ids[s.value], 'code': s.value} for s in skill_codes]}
    write_artifact('configs/taxonomy-v1.json', taxonomy)
    task_specs = [
        ('NETWORK_BASIC', 'NETWORK', 'NET_BASIC', 3, 30), ('LAN_CONNECTION', 'NETWORK', 'LAN_TCPIP', 3, 45),
        ('VPN_ACCESS', 'NETWORK', 'WIFI_VPN', 3, 45), ('DNS_RESOLUTION', 'NETWORK', 'DNS_CONNECTIVITY', 3, 45),
        ('PC_CHECK', 'HARDWARE', 'PC_HARDWARE', 3, 45), ('PRINT_DEVICE', 'HARDWARE', 'PRINTER_SUPPORT', 2, 30),
        ('OS_SUPPORT', 'SOFTWARE', 'OS_SUPPORT', 3, 60), ('APP_SUPPORT', 'SOFTWARE', 'APP_SUPPORT', 3, 45),
        ('IDENTITY_LOGIN', 'ACCOUNT_ACCESS', 'IDENTITY_ACCESS', 3, 20),
        ('ACCESS_PERMISSION', 'ACCOUNT_ACCESS', 'PERMISSION_SUPPORT', 3, 30),
        ('EMAIL_SERVICE', 'EMAIL_COLLAB', 'EMAIL_SUPPORT', 3, 30),
        ('COLLAB_SERVICE', 'EMAIL_COLLAB', 'COLLAB_SUPPORT', 3, 30),
    ]
    tasks = {name: {'category': category, 'required_skills': [{'skill_id': skill_ids[skill], 'code': skill,
               'min_level': level, 'mandatory': True, 'importance': 1.0, 'source': 'TASK_POLICY', 'evidence': None}],
               'estimated_minutes': minutes} for name, category, skill, level, minutes in task_specs}
    resource_reasons = ['NO_SKILL_CANDIDATE', 'NO_AVAILABLE_TECH', 'NO_CAPACITY', 'NO_ACTIVE_SLOT', 'DEFERRED_BY_BATCH']
    policy = {
        'version': 'policy-v1', 'taxonomy_version': 'taxonomy-v1',
        'source': 'synthetic_initial_configuration_not_enterprise_policy', 'validation_status': 'NOT_VALIDATED',
        'organization_timezone': 'Asia/Barnaul',
        'priority_matrix': {'LOW': {'LOW': 'P4_LOW', 'MEDIUM': 'P3_MEDIUM', 'HIGH': 'P2_HIGH'},
                            'MEDIUM': {'LOW': 'P3_MEDIUM', 'MEDIUM': 'P2_HIGH', 'HIGH': 'P2_HIGH'},
                            'HIGH': {'LOW': 'P2_HIGH', 'MEDIUM': 'P2_HIGH', 'HIGH': 'P1_CRITICAL'}},
        'resolution_sla_minutes': {'P1_CRITICAL': 120, 'P2_HIGH': 480, 'P3_MEDIUM': 1440, 'P4_LOW': 2880},
        'category_defaults': {'NETWORK': 'NETWORK_BASIC', 'HARDWARE': 'PC_CHECK', 'SOFTWARE': 'APP_SUPPORT',
                              'ACCOUNT_ACCESS': 'IDENTITY_LOGIN', 'EMAIL_COLLAB': 'EMAIL_SERVICE'},
        'tasks': tasks, 'horizon_minutes': 240,
        'solver': {'priority_weights': {'P2_HIGH': 9, 'P3_MEDIUM': 3, 'P4_LOW': 1}, 'alpha': 1, 'beta': 2, 'gamma': 2,
                   'ratio_scale_Q': 1000, 'risk_scale_minutes_H': 240, 'risk_threshold': 250, 'block_sla_risk': True,
                   'max_rebuilds_per_wakeup': 2, 'time_limit_seconds': 2.0, 'search_workers': 1, 'seed': 20261105,
                   'objective': 'M*U+V', 'M_rule': 'bounded_V_max_plus_one', 'deadline_hard_constraint': False},
        'nlp_threshold_grid': {'tau_score': [0.45, 0.55, 0.65, 0.75], 'tau_margin': [0.03, 0.07, 0.12]},
        'selected_nlp_thresholds': None, 'resource_review_non_blockers': resource_reasons,
        'review_blockers': ['INCOMPLETE_INFO', 'AMBIGUOUS', 'OTHER', 'UNKNOWN_SKILL', 'TEXT_TOO_LONG',
                            'POSSIBLE_MULTI_ISSUE', 'URGENCY_CONFLICT', 'CRITICAL', 'LOW_SCORE', 'LOW_MARGIN',
                            'NLP_ERROR', 'SLA_RISK', 'SLA_BREACHED', 'REOPEN_REQUEST', 'TECHNICIAN_UNABLE', 'DATA_CHANGED_AFTER_ASSIGNMENT'],
        'worker': {'job_poll_seconds': 1, 'batch_window_seconds': 5, 'max_batch_size': 20, 'sla_scan_seconds': 60,
                   'resource_rescan_seconds': 30, 'job_max_attempts': 3, 'retry_backoff_seconds': [5, 15, 45],
                   'job_lease_seconds': 120},
    }
    write_artifact('configs/policy-v1.json', policy)
    load_configuration(ROOT / 'configs')
    specifications = [
        (1, {'NET_BASIC': 3, 'LAN_TCPIP': 3, 'IDENTITY_ACCESS': 4, 'PERMISSION_SUPPORT': 3}, 60, 1),
        (2, {'NET_BASIC': 3, 'LAN_TCPIP': 3}, 60, 1),
        (3, {'PC_HARDWARE': 4, 'PRINTER_SUPPORT': 3}, 240, 4),
        (4, {'APP_SUPPORT': 4, 'OS_SUPPORT': 3}, 240, 4),
        (5, {'EMAIL_SUPPORT': 4, 'COLLAB_SUPPORT': 3, 'WIFI_VPN': 3, 'DNS_CONNECTIVITY': 3}, 240, 4),
    ]
    technicians = []
    for tech_id, skills, minutes, slots in specifications:
        resource = TechnicianResource(technician_id=tech_id, user_id=100 + tech_id, department_id=1,
             roles=['TECHNICIAN'], account_active=True, available=True, on_leave=False,
             shift_start='2026-11-05T02:00:00Z', shift_end='2026-11-05T10:00:00Z',
             capacity_minutes=minutes, max_active=slots, resource_version=1,
             skills=[{'code': c, 'level': level, 'verified_by': 900, 'verified_at': '2026-11-05T01:00:00Z'}
                     for c, level in skills.items()])
        technicians.append(resource.model_dump(mode='json'))
    write_artifact('configs/resources-v1.json', {'version': 'resources-v1', 'source': 'synthetic_role_play_not_real_staff',
        'verified_by_identity': '900 is a fictional Manager actor for seed only', 'skill_rubric': 'doc01-section4.2-level1-to5',
        'organization_timezone': 'Asia/Barnaul', 'technicians': technicians,
        'rare_skill_expected': {'tickets': [{'id': 1, 'skill': 'NET_BASIC', 'min_level': 3, 'minutes': 60},
                                          {'id': 2, 'skill': 'IDENTITY_ACCESS', 'min_level': 4, 'minutes': 60}],
                                'assignments': [[1, 2], [2, 1]]}})
    schemas = {}
    for module in (contracts, dataset, configuration):
        for name, value in vars(module).items():
            if isinstance(value, type) and issubclass(value, Contract) and value is not Contract:
                schemas[name] = value.model_json_schema()
    enum_values = {name: [item.value for item in value] for name, value in vars(enums).items()
                   if isinstance(value, type) and issubclass(value, enums.StrEnum) and value is not enums.StrEnum}
    write_artifact('configs/contracts-v1.schema.json', {'contract_version': 'contract-v1', 'models': schemas, 'enums': enum_values})
    print(f'Validated {len(tasks)} task policies, {len(technicians)} resources and {len(schemas)} DTO schemas; no DB writes or NLP execution')


if __name__ == '__main__':
    main()
