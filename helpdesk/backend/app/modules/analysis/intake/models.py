from app.models import table,pk,ref,stamp,C,S,I,JSON,U

ticket_intake_inputs=table('ticket_intake_inputs',pk(),ref('ticket_id','tickets.id'),
    C('input_revision',I,nullable=False),C('answers_json',JSON,nullable=False),
    C('input_hash',S(64),nullable=False),stamp(),U('ticket_id','input_revision'))
intake_assessments=table('intake_assessments',pk(),ref('analysis_id','nlp_analyses.id'),
    ref('ticket_id','tickets.id'),ref('intake_input_id','ticket_intake_inputs.id',True),
    C('input_revision',I,nullable=False),C('config_hash',S(64),nullable=False),
    C('proof_json',JSON,nullable=False),C('proof_hash',S(64),nullable=False),stamp(),
    U('analysis_id'),U('ticket_id','input_revision','config_hash'))
