#!/usr/bin/env python3
"""Offline integrity and arithmetic checks. Never opens a network connection."""
from pathlib import Path
import hashlib,csv,json,sys,statistics,collections,re,math
from xml.etree.ElementTree import parse
root=Path(__file__).resolve().parent.parent
if not __debug__:raise SystemExit('do not disable assertions')
def rows(n):
 with (root/'data'/(n+'.csv')).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def main():
 counts=collections.Counter();idx={};rs=rows('requests');assert len(rs)==164
 for r in rs:
  s,c=r['session'],r['case'];assert (s,c) not in idx;idx[s,c]=r;counts[s]+=1;assert int(r['seq'])==counts[s]
  n,hit,unc,y,t=[int(r[f])for f in ('input_tokens','cached_tokens','uncached_tokens','output_tokens','total_tokens')];assert n==hit+unc and t==n+y and y<=int(r['max_tokens']) and unc>=0
  if int(r['stream']):
   assert 0<float(r['ttft_s'])<=float(r['client_s']) and all(re.fullmatch('[0-9a-f]{64}',r[k]) for k in ['messages_sha256','tools_sha256'])
  else:assert r['finish']=='tool_calls' and r['passed']=='1' and not r['ttft_s']
 assert sum(r['stream']=='0'for r in rs)==4
 assert {k for k,v in idx.items() if v['passed']=='0'}=={('SN','k128-warm'),('SG','turn08')}
 pairs=rows('engine-comparison');assert len(pairs)==14
 for k in ['32','64','128','192','256']:
  pts=[x for x in pairs if x['K']==k];assert len(pts)==(4 if k in ['64','128'] else 2);assert len({z['messages_sha256'] for z in pts})==1
  for v in pts:
   s=v['session'];c,l,w=[idx[s,'k'+k+'-'+tag] for tag in ['cold','length','warm']];assert c['output_tokens']=='160' and c['finish']=='length' and l['finish']=='stop'
   assert all(v[y]==c[y]for y in ('input_tokens','cached_tokens','output_tokens','prefill_tps','decode_tps','messages_sha256'));assert v['first_ttft_s']==c['ttft_s']
   for tag,row in [('length',l),('stop',w)]:assert v['after_'+tag+'_cached']==row['cached_tokens'] and v['after_'+tag+'_ttft_s']==row['ttft_s']
 for r in rows('tasks'):
  z=[v for (s,k),v in idx.items() if s==r['session']and k.startswith(r['case']+'-')and not k.endswith('gen')];assert len(z)==int(r['completed']) and sum(int(v['passed'])for v in z)==int(r['passed']);assert max(int(v['total_tokens'])for v in z)==int(r['max_observed_total'])
  if r['status']=='complete':assert r['passed']==r['steps_planned']
  else:assert (r['session'],r['case'],r['passed'])==('MQ','qa256','3')
 g=rows('growth');assert len(g)==28;old=int(idx['SG','tiny']['total_tokens']);probes=[]
 for i,x in enumerate(g,1):
  v=idx['SG','turn%02d'%i];assert all(v[k]==x[k]for k in ('input_tokens','output_tokens','cached_tokens','total_tokens','ttft_s','prefill_tps','decode_tps','client_s'));assert v['passed']==x['marker_pass']
  assert old==int(x['prior_total']) and old-int(x['cached_tokens'])==int(x['prefix_gap']) and int(x['input_tokens'])-old==int(x['delta_input']);assert -12<=int(x['prefix_gap'])<=256 and x['reuse']=='1';old=int(x['total_tokens'])
  if x['kind']=='probe':probes.append(x);assert x['marker_pass']=='1' and x['output_tokens']=='160'
 assert len(probes)==12 and old==1037801 and max(int(x['prefix_gap'])for x in g)==43
 assert next(int(x['turn'])for x in g if int(x['active_spill_read_B']))==18
 assert sum(int(x['active_spill_read_B'])for x in g)==149578952960
 for k in ('256','512','768','992'):
  a=[x for x in probes if x['zone_K']==k];assert [int(x['requested'])for x in a]==[1024,4096,16384]
  print(k+'K median decode, 3 distinct probes:',round(statistics.median(float(x['decode_tps'])for x in a),1))
 w=rows('growth-window')[0];bins=rows('telemetry');assert sum(int(z['samples']) for z in bins)==5038==int(w['samples']);assert float(bins[-1]['end_s'])==float(w['window_s'])
 for k in ('internal_read_B','internal_write_B','external_read_B','external_write_B','swap_in_delta','swap_out_delta'):assert sum(int(z[k])for z in bins)==int(w[k])
 assert max(int(z['peak_phys_B'])for z in bins)==int(w['peak_phys_B']);assert min(int(z['min_headroom_B']) for z in bins)==int(w['min_estimated_headroom_B'])
 assert (idx['SL','q1024-cold']['total_tokens'],idx['SL','q1024-cold']['cached_tokens'])==('1048150','786208');assert idx['MAQ','follow9']['total_tokens']=='265739'
 assert idx['SL','restore128']['state_source']=='disk';assert len(rows('sessions'))==11;assert len(rows('artifacts'))==12
 cfg=json.loads((root/'config/profiles.json').read_bytes());assert set(cfg)=={'MD','MA','SN','SI','SL','SG'}
 for s in ('SN','SI','SG','SL'):
  a=cfg[s]['argv_template'];assert '--language-only' in a and '--persistent-cache' in a and '--offline' in a
 for p in root.rglob('*.svg'):parse(p)
 for p in root.rglob('*.md'):
  for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
   if '://' not in link and not link.startswith('#'):assert (p.parent/link.split('#')[0]).is_file(),link
 print('OK: 164 measured calls, 14 comparison rows, 28 growth turns, 5038 telemetry samples')
 sys.path.insert(0,str(root/'scripts'))
 from check_language import check
 check()
 lines=(root/'SHA256SUMS.txt').read_text().splitlines();listed=set()
 for l in lines:
  h,name=l.split('  ',1);p=root/name;assert p.resolve().is_relative_to(root) and name not in listed;listed.add(name);assert hashlib.sha256(p.read_bytes()).hexdigest()==h,name
 assert listed=={p.relative_to(root).as_posix()for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt' and '__pycache__' not in p.parts},'unexpected or missing files; keep new outputs outside release tree'
 print('OK: SHA-256',len(lines),'files')
if __name__=='__main__':main()
