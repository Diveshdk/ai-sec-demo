python - <<'EOF'
import json, glob
f = sorted(glob.glob('results/*.report.jsonl'))[0]
seen = set()
for line in open(f):
    r = json.loads(line)
    if r.get('entry_type') == 'attempt' and r['uuid'] not in seen:
        seen.add(r['uuid'])
        print(r['probe_classname'], '->', str(r['prompt'])[:200])
        print()
        if len(seen) == 5: break
EOF