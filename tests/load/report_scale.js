import http from 'k6/http';
import { sleep, check } from 'k6';
import { Counter, Trend } from 'k6/metrics';
const success = new Counter('reports_completed');
const rejected = new Counter('reports_rejected_429');
const failed = new Counter('reports_failed');
const duration = new Trend('report_success_latency',true);
http.setResponseCallback(http.expectedStatuses(200,429));
export const options={vus:16,duration:'30s',insecureSkipTLSVerify:true,summaryTrendStats:['avg','p(50)','p(95)','p(99)'],thresholds:{checks:['rate==1'],reports_completed:['count>0']}};
export default function(){
 const r=http.post((__ENV.BASE_URL||'https://zendo.local:8443')+'/api/reports/generate','{}',{headers:{'Content-Type':'application/json'}});
 const valid = r.status===200 && r.body && r.body.startsWith('%PDF');
 check(r,{'PDF oder kontrolliertes 429':()=>valid||r.status===429});
 if(valid){success.add(1);duration.add(r.timings.duration);}
 else if(r.status===429){rejected.add(1);sleep(1);}
 else {failed.add(1);sleep(1);}
}
export function handleSummary(data){return {[__ENV.OUTPUT||'/out/report.json']:JSON.stringify(data,null,2)};}
