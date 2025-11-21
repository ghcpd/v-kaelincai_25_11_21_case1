import json, sys
p='c:/c/chatWorkspace/results/aggregated_results.json'
with open(p) as f:
    data=json.load(f)
print('Summary:', data.get('summary'))
for d in data.get('details',[]):
    pf=d.get('pass_fail')
    sid=d['id']
    print(f"- {sid}: {pf}")
    pre=d.get('pre_result',{})
    post=d.get('post_result',{})
    if pf!='pass':
        print('   pre keys:', list(pre.keys()))
        print('   post keys:', list(post.keys()))
        if isinstance(post.get('res'), dict) and post.get('res',{}).get('status')=='ok':
            print('   res rows len:', len(post['res'].get('rows',[])))
        if 'error' in post:
            print('   post error:', post['error'])
        if 'error' in pre:
            print('   pre error:', pre['error'])
sys.exit(0)
