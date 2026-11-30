"""Offline checks; no connection to Kubernetes. pip install -r tests/requirements.txt"""
from pathlib import Path
import json
import yaml

ROOT = Path(__file__).resolve().parents[1]
objects = [o for f in sorted((ROOT/'k8s').rglob('*.yaml')) for o in yaml.safe_load_all(f.read_text(encoding='utf-8')) if o]
index = {(o['kind'], o['metadata'].get('namespace'), o['metadata']['name']): o for o in objects}
assert len(index) == len(objects), 'Duplicate resource identity'
external_secrets = {('zendo','db-secret'),('zendo','zendo-tls'),('monitoring','grafana-secret'),('monitoring','grafana-tls')}

def get(kind, ns, name):
    assert (kind,ns,name) in index, (kind,ns,name)
    return index[kind,ns,name]

def matches(selector, labels):
    return all(labels.get(k)==v for k,v in selector.items())

pods = []
for o in objects:
    ns=o['metadata'].get('namespace');name=o['metadata']['name'];kind=o['kind']
    assert o['metadata']['labels']['app.kubernetes.io/part-of']=='zendo', name
    if ns: get('Namespace',None,ns)
    if kind not in ['Deployment','StatefulSet','CronJob']: continue
    template = o['spec']['jobTemplate']['spec']['template'] if kind=='CronJob' else o['spec']['template']
    pod=template['spec'];pods.append((ns,template))
    if kind!='CronJob': assert matches(o['spec']['selector']['matchLabels'],template['metadata']['labels']),name
    for c in pod['containers'] + pod.get('initContainers',[]):
        for key in ['requests','limits']:
            assert {'cpu','memory'} <= c['resources'][key].keys(),name
        security=c.get('securityContext',{})
        assert security.get('runAsNonRoot',pod.get('securityContext',{}).get('runAsNonRoot')),name
        assert security['allowPrivilegeEscalation'] is False,name
        assert security['capabilities']['drop']==['ALL'],name
        if kind!='CronJob':
            assert c['livenessProbe']!=c['readinessProbe'],name
        for env in c.get('envFrom',[]):
            if 'configMapRef' in env: get('ConfigMap',ns,env['configMapRef']['name'])
        volume_names={v['name'] for v in pod.get('volumes',[])}
        assert all(m['name'] in volume_names for m in c.get('volumeMounts',[])),name
    for v in pod.get('volumes',[]):
        if 'configMap' in v: get('ConfigMap',ns,v['configMap']['name'])
        if 'persistentVolumeClaim' in v: get('PersistentVolumeClaim',ns,v['persistentVolumeClaim']['claimName'])
        if 'secret' in v: assert (ns,v['secret']['secretName']) in external_secrets,name
    if pod.get('serviceAccountName'): get('ServiceAccount',ns,pod['serviceAccountName'])
for o in objects:
    kind=o['kind'];ns=o['metadata'].get('namespace');s=o.get('spec',{})
    if kind=='Service':
        assert s['type']=='ClusterIP'
        targets=[p for n,p in pods if n==ns and matches(s['selector'],p['metadata']['labels'])]
        assert targets,o['metadata']['name']
        for port in s['ports']:
            assert all(any(cport['containerPort']==port['targetPort'] for c in p['spec']['containers'] for cport in c.get('ports',[])) for p in targets)
    if kind=='HorizontalPodAutoscaler': get(s['scaleTargetRef']['kind'],ns,s['scaleTargetRef']['name'])
    if kind=='Ingress':
        for rule in s['rules']:
            for path in rule['http']['paths']:
                service=path['backend']['service'];get('Service',ns,service['name'])
                # Anwendungsverkehr muss durch die WAF; Grafana (monitoring) hat eigenen Login.
                if ns=='zendo': assert service['name']=='waf','WAF bypass'
        for tls in s['tls']: assert (ns,tls['secretName']) in external_secrets
        if ns=='zendo': get('Middleware',ns,'security-headers')
assert get('Deployment','zendo','web')['spec']['replicas']>=2
# HPA-verwaltete Deployments: kein replicas-Feld (sonst überschreibt jedes apply den HPA), HPA-Minimum >= 2.
for name in ['api','waf']:
    assert 'replicas' not in get('Deployment','zendo',name)['spec'], f'{name}: replicas fights HPA'
    hpa=get('HorizontalPodAutoscaler','zendo',name)['spec']
    assert hpa['scaleTargetRef']=={'apiVersion':'apps/v1','kind':'Deployment','name':name} and hpa['minReplicas']>=2,name
api=get('Deployment','zendo','api')['spec']
assert api['strategy']['rollingUpdate']['maxUnavailable']==0
assert get('StatefulSet','zendo','db')['spec']['replicas']==1
# Embedded configurations parse as real YAML / JSON too.
for o in objects:
    if o['kind']=='ConfigMap':
        for name,data in o['data'].items():
            if name.endswith('.yaml'): yaml.safe_load(data)
            if name.endswith('.json'): json.loads(data)
assert get('ConfigMap','zendo','web-config')['data']['default.conf']==(ROOT/'frontend/nginx.conf').read_text()
print(f'PASS: {len(objects)} resources; YAML, embedded configs, labels/selectors, services/ports, volumes, ConfigMaps, secret contract, RBAC accounts, probes, resources, Non-Root, WAF routing and rollout.')

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--schema', action='store_true')
    args = parser.parse_args()
    if args.schema:
        import kubernetes_validate
        standard = [o for o in objects if not o['apiVersion'].startswith('traefik.io/')]
        for o in standard:
            kubernetes_validate.validate(o, desired_version='1.34.0', strict=True)
        print(f'PASS: {len(standard)} standard resources, strict Kubernetes 1.34 schema. Traefik CRD requires target-cluster validation.')

policy = get('NetworkPolicy','zendo','api-db')['spec']
assert policy['podSelector']['matchLabels']=={'app.kubernetes.io/name':'db'}
assert policy['ingress'][0]['ports']==[{'protocol':'TCP','port':5432}]
assert {p['podSelector']['matchLabels']['app.kubernetes.io/name'] for p in policy['ingress'][0]['from']}=={'api','backup'}
assert all('namespaceSelector' not in p for p in policy['ingress'][0]['from'])
for o in objects:
    if o['kind']=='NetworkPolicy':
        ns=o['metadata']['namespace']
        for direction,peer_key in [('ingress','from'),('egress','to')]:
            for rule in o['spec'].get(direction,[]):
                for peer in rule.get(peer_key,[]):
                    if 'podSelector' not in peer: continue
                    selected_ns=peer.get('namespaceSelector',{}).get('matchLabels',{}).get('kubernetes.io/metadata.name',ns)
                    assert any(n==selected_ns and matches(peer['podSelector'].get('matchLabels',{}),p['metadata']['labels']) for n,p in pods) or selected_ns=='kube-system',o['metadata']['name']
print('PASS: NetworkPolicy peer labels resolve; database ingress limited to same-namespace API/backup.')
