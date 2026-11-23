"""Full assessment matrix using containerized k6; no host k6 needed."""
import argparse, json, subprocess
from datetime import datetime, timezone
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--output-dir',help='Dedicated result directory; defaults to a new timestamped directory per run');p.add_argument('--case',action='append',help='Run selected case name(s), e.g. large-10-0; repeat for multiple cases');p.add_argument('--list',action='store_true',help='Print the twelve cases without sending requests');p.add_argument('--base-url',required=True);p.add_argument('--observe-cluster',action='store_true',help='Read-only kubectl metrics every 5s; verify current context first');p.add_argument('--network');p.add_argument('--loadbalancer');p.add_argument('--soak-only',action='store_true');p.add_argument('--skip-soak',action='store_true');a=p.parse_args()
if a.network and a.base_url=='https://zendo.local:8443':a.base_url='https://zendo.local'
network_args=[]
if a.network:
    if not a.loadbalancer:raise SystemExit('--network requires --loadbalancer')
    ip=subprocess.check_output(['docker','inspect','-f','{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}',a.loadbalancer],text=True).strip()
    network_args=['--network',a.network,'--add-host','zendo.local:'+ip]
root=Path(__file__).resolve().parents[1]
out=Path(a.output_dir).resolve() if a.output_dir else root/'artifacts/load'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
out.mkdir(parents=True,exist_ok=True)
print(f'Results: {out}',flush=True)
# One row per grading case, in the same order as the documentation.
cases = [
    ('web',10,0,False), ('web',100,1,False),
    ('web',1000,5,False), ('web',1000,1,False), ('web',0,0,True),
    ('normal',10,0,False), ('normal',100,1,False), ('normal',1000,5,False),
    ('large',10,0,False), ('large',100,1,False),
    ('large-allowed',1000,5,False), ('large',1000,5,False),
]
if a.soak_only: cases = [case for case in cases if case[3]]
if a.skip_soak: cases = [case for case in cases if not case[3]]
if a.case:
    cases = [case for case in cases if ('web-soak' if case[3] else f'{case[0]}-{case[1]}-{case[2]}') in a.case]
    if len(cases) != len(set(a.case)): raise SystemExit('Unknown or filtered case name')
if a.list:
    for number,case in enumerate(cases,1): print(number,case)
    raise SystemExit(0)
results=[]
for mode,n,r,soak in cases:
    name='web-soak' if soak else f'{mode}-{n}-{r}'
    cmd=['docker','run','--rm','--add-host','zendo.local:host-gateway','-v',f'{root}/tests:/tests:ro','-v',f'{out}:/out','grafana/k6:latest','run','--quiet','-e',f'BASE_URL={a.base_url}','-e',f'MODE={mode}','-e',f'VUS={n}','-e',f'RAMP={r}','-e',f'SOAK={int(soak)}','-e',f'OUTPUT=/out/{name}.json','/tests/load/load.js']
    if a.network:cmd=cmd[:3]+network_args+cmd[5:]
    if mode.startswith('large'):
        cmd=['python',str(root/'tests/load/large_load.py'),'--url',a.base_url,'--requests',str(n),'--ramp',str(r),'--output',str(out/(name+'.json'))]
    if mode.startswith('large') and a.network:
        cmd=['docker','run','--rm',*network_args,'-v',f'{root}/tests:/tests:ro','-v',f'{out}:/out','--entrypoint','python','zendo-api:1.0.0','/tests/load/large_load.py','--url',a.base_url,'--connect-host',a.loadbalancer,'--requests',str(n),'--ramp',str(r),'--output',f'/out/{name}.json']
    if mode=='large-allowed': cmd.append('--allow-429')
    print(f'Start {name}',flush=True)
    import threading, time
    stop=threading.Event()
    def observe():
        with (out/(name+'-resources.jsonl')).open('w') as samples:
            while not stop.is_set():
                sample={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
                for key,args in [('replicas',['get','deployments','-o','json']),('pods',['get','pods','-o','json']),('resources',['top','pods','--containers'])]:
                    try:
                        result=subprocess.run(['kubectl','-n','zendo',*args],capture_output=True,text=True,timeout=10)
                        sample[key]={'exit_code':result.returncode,'output':result.stdout if result.returncode==0 else result.stderr}
                    except (OSError,subprocess.TimeoutExpired) as e: sample[key]={'unavailable':str(e)}
                samples.write(json.dumps(sample)+'\n');samples.flush()
                stop.wait(5)
    monitor=threading.Thread(target=observe) if a.observe_cluster else None
    if monitor: monitor.start()
    try:
        with (out/(name+'.log')).open('w') as f:code=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT).returncode
    finally:
        stop.set()
        if monitor: monitor.join()

    results.append({'case':name,'exit_code':code});print(f'{name}: exit {code}',flush=True)
    (out/('soak-results.json' if a.soak_only else 'matrix-results.json')).write_text(json.dumps(results,indent=2))
raise SystemExit(any(r['exit_code'] for r in results))
