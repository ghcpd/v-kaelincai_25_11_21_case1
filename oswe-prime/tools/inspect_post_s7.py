import json
p='c:/c/chatWorkspace/Project_B_EnhancedReportService/results/results_post.json'
with open(p) as f:
    data=json.load(f)
for r in data:
    if r['id']=='s7':
        print('post s7 result keys:', r['result'].keys())
        print(json.dumps(r['result'], indent=2))
        break
else:
    print('s7 not found')
