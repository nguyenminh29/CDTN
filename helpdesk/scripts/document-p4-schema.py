"""Generate physical ERD from the inspected MySQL database, never ticket contents."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from sqlalchemy import inspect
from app.core.database import Database
from app.core.config import Settings
out=['# Schema vật lý P4 trên MySQL 8.4.13','',
'Đối chiếu trực tiếp `helpdesk_dev`, migration `p4_002`, 06/11/2026. Bảng Alembic không nằm trong ERD nghiệp vụ. FK dùng RESTRICT; schema/model không drift theo MySQL integration test. [DDL đầy đủ](../../evidence/2026-11-06/P4-01-05/schema-current.json).','',
'```mermaid','erDiagram']
db=Database(Settings().db_config_path)
with db.engine.connect() as c:
    schema=inspect(c)
    for name in sorted(t for t in schema.get_table_names() if t!='alembic_version'):
        pk=set(schema.get_pk_constraint(name)['constrained_columns'])
        fks=schema.get_foreign_keys(name)
        foreign={column for fk in fks for column in fk['constrained_columns']}
        out.append('    '+name+' {')
        for column in schema.get_columns(name):
            key=' PK' if column['name'] in pk else ' FK' if column['name'] in foreign else ''
            typename=str(column['type']).split('(')[0].replace(' ','_')
            out.append('        '+typename+' '+column['name']+key)
        out.append('    }')
    for name in sorted(t for t in schema.get_table_names() if t!='alembic_version'):
        for fk in schema.get_foreign_keys(name):
            col=fk['constrained_columns'][0]
            nullable=next(x['nullable'] for x in schema.get_columns(name) if x['name']==col)
            out.append(f'    {fk["referred_table"]} '+('o|' if nullable else '||')+f'--o{{ {name} : "{col}"')
out+=['```','',
'Guard ownership: `ticket_assignments.active_ticket_id` được sinh khi ended_at NULL, UNIQUE. Không có cột current_technician_id làm nguồn owner thứ hai. Các unique khác: email, role pair, technician user, skill pair, policy version, ticket code, analysis ticket/revision/config, job/review/notification dedupe, idempotency user/operation/key.','',
'Index queue ưu tiên trạng thái/priority_rank/deadline; job status/available_at/id; assignment technician/ended_at; events ticket/created_at/id. Required skills là snapshot hiện hành, trước khi bỏ được lưu trong event/analysis. Các tính tổng workload được tính từ nguồn chuẩn, không lưu counter độc lập.','']
(ROOT/'docs/implementation/p4-schema.md').write_text('\n'.join(out),encoding='utf-8')
db.close()
print('Physical ERD generated from MySQL metadata')
