import json
with open('report.json', 'r', encoding='utf-8') as f:
    d = json.load(f)
suites = d['suites']
print(f'套件数: {len(suites)}')
for s in suites:
    print(f'  {s["name"]}: {s["passed"]}/{s["total"]} 通过')