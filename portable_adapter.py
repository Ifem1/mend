"""Future AGI callable; loads only explicitly supplied, trusted local integration code."""
import json,re,importlib.util
from pathlib import Path
root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('trusted_candidate',root/'candidate.py')
target=importlib.util.module_from_spec(spec);spec.loader.exec_module(target)
cases={x['id']:x for x in json.loads((root/'contract.json').read_text())}
def workflow(turn):
    m=re.search(r'PORTABLE:([CT][0-9]{2}):([01]{1,6}|v1)',turn.new_message['content'])
    if not m:raise ValueError('Invalid task marker')
    case,mapping=m.groups()
    return json.dumps(target.run(mapping,cases[case]['input'],str(root/'ledger.sqlite')),sort_keys=True)
