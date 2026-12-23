"""Audit a billed design stopped before the driver returned. Never eligible."""
from datetime import datetime
from quantevo.p05g.billing import compute_client_conservative_reserve_micro
from quantevo.p05g.runtime import snapshot_digest
from quantevo.p05i.finalize import publish
from . import DESIGN, read, digest, fingerprint, require, route


def design_failure(db, root, dest):
    from quantevo.p05k.pilot import config
    s = read(root/'state.json')
    uid = root.name
    require(s['run'] == s['chain_id'] == uid == 'k-'+s['task_id'] and
            s['status'] == 'budget_stopped' and s['calls'] == 1 and not s['tools'] and
            not s.get('submitted') and not s.get('drafts') and not any((root/'answers').iterdir()),
            'not a stopped initial request')
    for folder, field in [('trace','history'), ('workspace','snapshot'), ('config','config')]:
        require(snapshot_digest(root/folder) == s[field], 'interrupted snapshot drift')
    req = read(root/'requests/1.json')
    step, = read(root/'reasoning.json')
    model = DESIGN['model']
    thinking = route(s['reasoning'], req, [])
    require(step['request'] == fingerprint(req) and step['thinking'] == thinking and
            s['model'] == model and s['panel_kind'] == 'real_16y' and s['egress_scope'] == 'signed_aggregate_only',
            'interrupted route drift')
    payload = dict(model=model, messages=req['messages'], temperature=.4, stream=True,
                   max_tokens=min(req.get('max_tokens') or 4096,4096),
                   stream_options=dict(include_usage=True), enable_thinking=thinking)
    if req.get('tools'):
        payload['tools'] = req['tools']
    reserve = compute_client_conservative_reserve_micro(model_id=model, payload=payload, cfg=config())['reserved_micro']
    row, = db.execute("""select request_fp, role, model, observed_model, state, attempt_index,
        reserved_micro, charged_micro, prompt_tokens, completion_tokens, reasoning_tokens,
        created_utc, settled_utc, note from tickets where run_id=? and chain_id=?""", (uid,uid)).fetchall()
    require(row[:7] == (fingerprint(payload),'research',model,model,'bound_exceeded',1,reserve), 'ticket drift')
    cost, inputs, outputs, reasoning, start, end, note = row[7:]
    require(cost == 2*inputs + 8*outputs == round(s['cny']*1e6) and cost > reserve and
            0 <= reasoning <= outputs and db.execute('select tripped,reason from breaker').fetchone() == (1,note)
            and s['stop_reason'].endswith(note), 'overshoot not reconciled')
    stopped = dict(state='bound_exceeded', reserved_micro=reserve, micro=cost,
                   inputs=inputs, outputs=outputs, visible=outputs-reasoning, reasoning=reasoning,
                   ticket_seconds=(datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds(),
                   seconds=None, calls=None, call=1, **step)
    publish(dest/'interrupted.json', stopped)
    result = dict(task=s['task_id'], arm=s['arm'], mode=s['mode'], calls=1, status=s['status'],
                  seconds=s['elapsed'], research_micro=cost, total_micro=cost, draft_micro=0,
                  final_micro=0, reference_micro=0, checks=dict(engineering=False),
                  draft_approved=False, errors=[s['stop_reason']], valid_complete=False, verdict=None,
                  research_status='not_validated', source_status='not_submitted')
    publish(dest/'audit.json', dict(summary=result, question=s['question'], model=model,
        panel_sha256=s['panel_sha256'], package=None, experiments=[], history=s['history'],
        attempts=[dict(call=1, request=digest(root/'requests/1.json'), answer=None, fault='bound_exceeded')]))
    return result
