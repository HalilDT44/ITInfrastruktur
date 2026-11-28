"""Memory-bounded TLS load generator: streams 5 MiB per request from a shared chunk."""
import argparse, asyncio, hashlib, json, ssl, statistics, time
from pathlib import Path
from urllib.parse import urlsplit
p=argparse.ArgumentParser();p.add_argument('--allow-429',action='store_true');p.add_argument('--url',default='https://zendo.local:8443');p.add_argument('--connect-host');p.add_argument('--requests',type=int,default=100);p.add_argument('--ramp',type=float,default=1);p.add_argument('--output',default='artifacts/large-stream.json');a=p.parse_args()
url=urlsplit(a.url);chunk=b'x'*65536;size=5*1024*1024;expected=hashlib.sha256(chunk*80).hexdigest();results=[]
async def send(i):
    await asyncio.sleep(i*a.ramp/a.requests)
    start=time.perf_counter();writer=None
    try:
        async with asyncio.timeout(180):
            reader,writer=await asyncio.open_connection(a.connect_host or ('127.0.0.1' if url.hostname=='zendo.local' else url.hostname),url.port or 443,ssl=ssl._create_unverified_context(),server_hostname=url.hostname,limit=65536)
            writer.write(f'POST /api/submissions HTTP/1.1\r\nHost: {url.netloc}\r\nContent-Type: application/octet-stream\r\nContent-Length: {size}\r\nConnection: close\r\n\r\n'.encode())
            for _ in range(80):writer.write(chunk);await writer.drain()
            head=await reader.readuntil(b'\r\n\r\n');code=int(head.split(b' ')[1]);body=await reader.read()
            # Chunked transfer encoding is decoded below when present.
            if b'transfer-encoding: chunked' in head.lower():
                decoded=bytearray()
                while body:
                    length,body=body.split(b'\r\n',1);n=int(length,16)
                    if n==0:break
                    decoded.extend(body[:n]);body=body[n+2:]
                body=bytes(decoded)
            value=json.loads(body) if code==200 else {}
            ok=code==200 and value.get('bytes')==size and value.get('sha256')==expected
            results.append({'status':code,'ok':ok,'seconds':time.perf_counter()-start})
    except Exception as e:results.append({'status':0,'ok':False,'error':str(e),'seconds':time.perf_counter()-start})
    finally:
        if writer:writer.close()
async def main():await asyncio.gather(*(send(i) for i in range(a.requests)))
start=time.perf_counter();asyncio.run(main());times=sorted(r['seconds'] for r in results)
report={'requests':a.requests,'ramp':a.ramp,'bytes_per_request':size,'elapsed':time.perf_counter()-start,'success':sum(r['ok'] for r in results),'failed':sum(not r['ok'] and not (a.allow_429 and r['status']==429) for r in results),'rejected':sum(r['status']==429 for r in results),'status_codes':{str(c):sum(r['status']==c for r in results) for c in set(r['status'] for r in results)},'throughput':len(results)/(time.perf_counter()-start),'p50':times[int(len(times)*.5)],'p95':times[min(len(times)-1,int(len(times)*.95))],'p99':times[min(len(times)-1,int(len(times)*.99))],'results':results}
# Replace atomically: earlier runs may have been written by k6's different UID.
# The shared output directory is writable; replacing a file needs no root user.
import tempfile, os
output = Path(a.output)
output.parent.mkdir(exist_ok=True, parents=True)
with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output.parent, delete=False) as handle:
    json.dump(report, handle, indent=2)
    temporary = handle.name
os.replace(temporary, output)
print({k:v for k,v in report.items() if k!='results'})
raise SystemExit(report['failed']>0 or report['success']==0)
