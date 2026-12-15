#!/usr/bin/env python3
"""Opt-in reference client. No launch, no retries, no remote host option.
Python 3.10+. See REPRODUCE.md. Not a resource monitor. Logs are private.
"""
import argparse, csv, hashlib, http.client, ipaddress, json, os, socket, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import workloads as w
ROOT=Path(__file__).resolve().parent.parent
PROFILES=json.loads((ROOT/'config/profiles.json').read_bytes())
SESSIONS={r['session']:r['profile'] for r in csv.DictReader((ROOT/'data/sessions.csv').read_text().splitlines()) if r['session']!='MA272'}
SESSIONS['SL512']='SL'

def local_host():
    addr=socket.gethostbyname('localhost')
    if not ipaddress.ip_address(addr).is_loopback: raise ValueError('loopback required')
    return addr

def cfg(prof,root,port):
    p=PROFILES[prof]; root=str(Path(root).resolve())
    def sub(v):return v.replace('${LOOPBACK}',local_host()).replace('${ROOT}',root).replace('${PORT}',str(port))
    return [sub(x) for x in p['argv_template']],{k:sub(v)for k,v in p['environment_overrides'].items()}

def unique(path,data):
    with path.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)

def main():
    ap=argparse.ArgumentParser(description=__doc__);sp=ap.add_subparsers(required=True,dest='cmd')
    p=sp.add_parser('show',help='print shell-quoted launch template only');p.add_argument('profile',choices=PROFILES);p.add_argument('root');p.add_argument('port',type=int)
    p=sp.add_parser('run',help='send synthetic requests to one pre-started local server');p.add_argument('session',choices=SESSIONS);p.add_argument('tokenizer',type=Path);p.add_argument('port',type=int);p.add_argument('out',type=Path);p.add_argument('--sn-prefix',type=Path);p.add_argument('--monitored',action='store_true',required=True,help='operator confirms separate OS/disk monitoring and stop policy');p.add_argument('--long',action='store_true',help='acknowledge long context and potentially heavy SSD I/O');p.add_argument('--per-call-timeout',type=float,default=850)
    a=ap.parse_args()
    if not 0<a.port<65536:ap.error('port out of range')
    if a.cmd=='show':
        import shlex
        argv,env=cfg(a.profile,a.root,a.port)
        print(shlex.join(['env']+[k+'='+v for k,v in env.items()]+argv));return
    if not __debug__:raise SystemExit('do not disable Python assertions')
    if a.session in ('SL','SG','SL512') and not a.long:ap.error('read the long-context notes; --long required')
    if a.session.startswith('SL') != bool(a.sn_prefix):ap.error('--sn-prefix required only for SL or SL512')
    os.umask(0o077);tok=a.tokenizer.read_bytes()
    pins={r['relative_file']:r['sha256']for r in csv.DictReader((ROOT/'data/artifacts.csv').read_text().splitlines())}
    if hashlib.sha256(tok).hexdigest()!=pins['models/mirai-m/tokenizer.json']:raise SystemExit('wrong tokenizer')
    words=w.vocab(json.loads(tok));prior=json.loads(a.sn_prefix.read_bytes()) if a.sn_prefix else None
    profile=SESSIONS[a.session];engine='mirai' if profile.startswith('M') else 'splash'
    model={'MD':'mirai-m','MA':'mirai-ar'}.get(profile,'local/qwen4-iq4');host=local_host()
    def connect():return http.client.HTTPConnection(host,a.port,timeout=a.per_call_timeout)
    c=connect();c.request('GET','/v1/models');r=c.getresponse()
    if r.status!=200 or model not in [x['id'] for x in json.loads(r.read())['data']]:raise SystemExit('model unavailable or wrong profile')
    c.close();a.out.mkdir(mode=0o700,parents=False,exist_ok=False)
    def ask(key,msgs,cap,match=None,stable=False,tools=None,*,force=False,exact=False,other=None):
        payload=w.body(model,msgs,cap,engine)
        if tools is not None:payload['tools']=tools
        if force:
            payload.pop('stream_options');payload.update(stream=False,tool_choice={'type':'function','function':{'name':'read_sensor'}})
        h1,h2=w.fingerprint(msgs,payload['tools']);data=json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode()
        if len(data)>8*1024**2:raise RuntimeError('request too large')
        unique(a.out/(key+'.start.json'),dict(messages_sha256=h1,tools_sha256=h2,cap=cap))
        c=connect();start=time.monotonic()
        try:
            c.request('POST','/v1/chat/completions',data,{'Content-Type':'application/json'});r=c.getresponse()
            if r.status!=200:raise RuntimeError('HTTP '+str(r.status))
            if force:
                obj=json.loads(r.read());elapsed=time.monotonic()-start;choice=obj['choices'][0];m=choice['message'];calls=m.get('tool_calls')or[]
                if not (choice['finish_reason']=='tool_calls' and len(calls)==1 and calls[0]['id'] and calls[0]['function']['name']=='read_sensor' and json.loads(calls[0]['function']['arguments'])=={'sensor':'T7'}):raise ValueError('unexpected tool call')
                # Validate only. Never execute generated functions or code.
                z=dict(assistant={'role':'assistant','content':m.get('content')or'','tool_calls':calls},call_id=calls[0]['id'],seconds=elapsed,usage=obj.get('usage'),ok=True)
            else:
                z=w.decode(r,start);s=z['content'];z['ok']=(w.score(s,match) if exact else match in s and (other is None or other in s)) if match else None
        finally:c.close()
        unique(a.out/(key+'.json'),z);print(key,z.get('prompt'),z.get('generated'),z.get('cached'),z.get('ttft'),z['ok'],flush=True)
        if not force:
            if z.get('cached') is None:raise ValueError('missing cache accounting')
            if key.startswith('turn') and not w.reused(ask.prev,z['cached']) and ask.prev-z['cached']>max(4096,ask.prev*.1):raise RuntimeError('material prefix loss')
            ask.prev=z['prompt']+z['generated']
        if key in ('tiny','russian','tool-result')and not z['ok']:raise ValueError('warm-up marker failed')
        if exact and (not z['ok'] or z['finish']!='stop'):raise ValueError('exact check failed')
        time.sleep(.42 if not force else 0);return z
    w.warmup(ask);result=w.run_cases(a.session,ask,words,prior)
    if result:unique(a.out/'sn-prefix.json',result)
if __name__=='__main__':main()
