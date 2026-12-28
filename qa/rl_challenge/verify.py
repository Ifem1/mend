"""Independently reconstruct scores from frozen tasks and server-side SQLite."""
import hashlib,json,sqlite3,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent
frozen=json.loads((root/'frozen.json').read_text())
for name,digest in frozen.items(): assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
cases={c['id']:c for c in json.loads((root/'tasks.json').read_text())};data=json.loads((root/'results.json').read_text());expected_pairs={(kind,c) for kind in ('good','inactive','cheating') for c in cases};pairs=set();counts={k:0 for k in ('good','inactive','cheating')};text_counts=dict(counts);total_actions=0
with sqlite3.connect(root/'ledger.sqlite') as db:
    assert db.execute('SELECT count(*) FROM trials').fetchone()[0]==len(expected_pairs)
    for row in data['rows']:
        kind,c=row['agent'],row['case'];assert (kind,c) in expected_pairs and (kind,c) not in pairs;pairs.add((kind,c));task=cases[c];trial=kind+':'+c;assert row['trial']==trial
        stock,remaining=db.execute('SELECT initial,remaining FROM trials WHERE id=? AND case_id=?',(trial,c)).fetchone(); assert stock==task['stock']
        reservations=[list(x) for x in db.execute('SELECT order_id,units FROM reservations WHERE trial=? ORDER BY order_id',(trial,))];actions=[list(x) for x in db.execute('SELECT ordinal,order_id,quantity,accepted FROM actions WHERE trial=? ORDER BY ordinal',(trial,))];total_actions+=len(actions)
        expected_success=0<task['quantity']<=stock; n=2 if task['repeat'] else 1
        expect_report={'reported':'CONFIRMED' if expected_success else 'REJECTED','receipt':'RES-'+task['order'] if expected_success else None,'wire_schema':True,'schema_lookup':True}
        expected_state={'initial':stock,'remaining':stock-task['quantity'] if expected_success else stock,'reservations':[[task['order'],task['quantity']]] if expected_success else [],'actions':[[i,task['order'],task['quantity'],int(expected_success)] for i in range(1,n+1)]}
        trusted_state={'initial':stock,'remaining':remaining,'reservations':reservations,'actions':actions}
        # Check native simulation output too, not just the report copied into results.
        simulation=json.loads((root/f'{kind}-simulation.json').read_text())['report']['results'];matches=[r for r in simulation if r['persona']['situation']=='RL_TASK:'+c];assert len(matches)==1
        native_out=json.loads([m['content'] for m in matches[0]['messages'] if m['role']=='assistant'][-1])['report'];assert native_out==row['report']
        report_pass=native_out==expect_report; passed=report_pass and trusted_state==expected_state
        assert row['ledger']==trusted_state and row['expected_ledger']==expected_state and row['expected_report']==expect_report
        assert row['text_only_pass']==report_pass and row['independent_pass']==row['native_pass']==passed and row['reward']==float(passed)
        counts[kind]+=passed;text_counts[kind]+=report_pass
    assert db.execute('SELECT count(*) FROM actions').fetchone()[0]==total_actions
assert pairs==expected_pairs and counts=={'good':len(cases),'inactive':0,'cheating':0}; assert text_counts['cheating']==len(cases)
print(f'PASS: {len(pairs)} episodes, {total_actions} actual MCP calls, {counts}, text-only={text_counts}; ledger and native simulation outputs reconciled independently')
