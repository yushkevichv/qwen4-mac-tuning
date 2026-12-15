#!/usr/bin/env python3
"""Offline review helper. No network, tokenization, inference or writes.
Without arguments verifies only published annotations and joins. Optional path:
JSONL objects with 'session', 'case', 'content' for all 160 text replies.
Never send confidential replies to a public repository.
"""
from pathlib import Path
import csv,json,re,sys,unicodedata as ud,collections
if not __debug__:raise SystemExit('Assertions required')
ROOT=Path(__file__).resolve().parent.parent
import unicodedata as ud
han=re.compile(r'[\u3007\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002a6df\U0002a700-\U0002ee5f\U0002f800-\U0002fa1f\U00030000-\U0003347f]+')
def language(s):
 words=re.findall(r'[^\W\d_]+',s,re.U);mixed=[];lat=[];cyr=[]
 for word in words:
  tags={ud.name(c,'').split(' ')[0]for c in word}
  if {'LATIN','CYRILLIC'}<=tags:mixed.append(word)
  elif tags=={'LATIN'}:lat.append(word)
  elif 'CYRILLIC' in tags:cyr.append(word)
 return dict(han=han.findall(s),mix=mixed,lat=lat,cyr=len(cyr))

def counts(s):
    a=language(s);return (len(a['han']),sum(map(len,a['han'])),len(a['mix']),len(a['lat']),a['cyr'])

def read(n):
    with (ROOT/'data'/n).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))

def check():
    requests=read('requests.csv');audit=read('language-audit.csv');samples=read('language-examples.csv')
    key=lambda r:r['session']+'/'+r['case']
    lookup={key(r):r for r in requests};assert len(audit)==len(lookup)==len(requests)==164
    assert [key(z) for z in audit]==[key(z) for z in requests]
    scanned={}
    for r in audit:
        k=key(r);v=lookup[k];assert v['profile']==r['profile']
        fields=[r[n]for n in ('han_runs','han_chars','mixed_words','latin_runs','cyrillic_runs')]
        if v['stream']=='0':
            assert not any(fields) and r['review']=='tool_only';continue
        scanned[k]=tuple(map(int,fields));assert scanned[k][:3]==(0,0,0)
    assert len(scanned)==160 and sum(k.startswith('M') for k in scanned)==79
    assert sum(v['output_tokens']=='160' for v in requests if v['stream']=='1')==30
    flags={key(v):v['review']for v in audit if v['review'] not in ('tool_only','no_clear_switch')}
    assert flags=={'SN/k64-cold':'english_insertion','SN/k128-warm':'english_refusal','SG/turn08':'off_task_english'}
    assert len([k for k in flags if lookup[k]['output_tokens']=='160'])==1
    assert lookup['SN/k64-cold']['passed']=='1' and all(lookup[k]['passed']=='0'for k in ('SN/k128-warm','SG/turn08'))
    sub=[v for v in samples if v['set']=='secondary'];syn=[v for v in samples if v['set']=='synthetic']
    assert len(sub)==8 and len({v['output']for v in sub})==7
    assert {v['output']:v['kind']for v in syn}==flags and all(v['literal_in_originating_input']=='no'for v in syn)
    assert collections.Counter(z['kind']for z in sub)=={'mixed_word':3,'english_phrase':2,'han':2,'hyphen_switch':1}
    assert sum(counts(r['fragment'])[1]for r in sub)==6
    for v in sub:
        a=language(v['fragment']);assert bool(a['mix'])==(v['kind']=='mixed_word') and bool(a['han'])==(v['kind']=='han')
        assert v['literal_in_originating_input']=='no'
    assert [len({v['output'] for v in sub if v['output'].startswith(g)}) for g in ('R1','R2','R3')]==[1,2,4]
    print('OK: 160 synthetic replies, 4 tool exclusions, 3 reviewed events; 8 supplementary occurrences / 7 flagged texts')
    return scanned,syn

if __name__=='__main__':
    checked,examples=check()
    if len(sys.argv)>2:raise SystemExit('optional: path to local JSONL, see docstring')
    if len(sys.argv)==2:
        seen=set();matches=0
        with Path(sys.argv[1]).open(encoding='utf-8')as f:
            for line in f:
                x=json.loads(line);k=x['session']+'/'+x['case'];assert k in checked and k not in seen;seen.add(k)
                matches+=counts(x['content'])==checked[k]
                for v in examples:
                    if k==v['output']:assert v['fragment'] in x['content']
                print(k,*counts(x['content']))
        print('script counts identical to saved observations:',matches,'of',len(seen))
        if seen!=set(checked) or matches!=len(seen):raise SystemExit('different coverage or script counts; review manually')
        print('Script counts are not semantic judgments. Review terms and language choice separately.')
