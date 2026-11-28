import json
from pathlib import Path
x=json.loads(Path('k8s/stack.yaml').read_text())['items']
assert all(o['metadata'].get('labels',{}).get('app.kubernetes.io/part-of')=='zendo' for o in x)
TIERS={'edge','frontend','backend','data','monitoring','platform'}
for o in x:assert o['metadata']['labels'].get('tier') in TIERS,(o['kind'],o['metadata']['name'])
for o in x:
    if o['kind'] not in ['Deployment','StatefulSet','CronJob']:continue
    tpl=o['spec']['jobTemplate']['spec']['template'] if o['kind']=='CronJob' else o['spec']['template']
    pod=tpl['spec']
    assert tpl['metadata']['labels']['tier']==o['metadata']['labels']['tier'],o['metadata']['name']
    for c in pod['containers']+pod.get('initContainers',[]):
        assert c['resources']['requests'] and c['resources']['limits'],o['metadata']['name']
        assert c['securityContext'].get('runAsNonRoot',pod.get('securityContext',{}).get('runAsNonRoot')),o['metadata']['name']
        assert ':' in c['image'] and not c['image'].endswith((':latest',':nginx')),c['image']
    for c in pod['containers']:
        if o['kind']!='CronJob':assert c['livenessProbe']!=c['readinessProbe'],o['metadata']['name']
assert len([o for o in x if o['kind']=='NetworkPolicy'])>=10
assert all(o['spec']['replicas']>=2 for o in x if o['kind']=='Deployment' and o['metadata']['namespace']=='zendo')
print('PASS: Labels/tier, Requests/Limits (inkl. initContainers), Non-Root, gepinnte Images, distinct probes, NetworkPolicies, replicas.')
