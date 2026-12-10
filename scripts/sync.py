#!/usr/bin/env python3
"""Sync a curated watchlist from CCF-Deadlines. No prediction is promoted on a guess."""
import argparse, datetime as dt, json, re, sys, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo
import yaml
ROOT=Path(__file__).resolve().parents[1]
SOURCE='https://ccfddl.com/conference/allconf.yml'
RAW='https://raw.githubusercontent.com/ccfddl/ccf-deadlines/main/conference'
RAW_PATHS={
    'acl':'AI/acl.yml', 'ijcai':'AI/ijcai.yml', 'sigir':'DB/sigir.yml',
    'icml':'AI/icml.yml', 'kdd':'DB/sigkdd.yml', 'colm':'AI/colm.yml',
    'neurips':'AI/nips.yml', 'cikm':'DB/cikm.yml', 'emnlp':'AI/emnlp.yml',
    'aaai':'AI/aaai.yml', 'wsdm':'DB/wsdm.yml', 'iclr':'AI/iclr.yml',
    'www':'MX/www.yml',
}
MIN_SOURCE_COVERAGE=10
UTC=dt.timezone.utc
ALIASES={'www':{'www','the web conference','thewebconf'},'neurips':{'neurips','nips'}}
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Personal-Deadline-Watch/1.0','Accept':'text/plain, application/yaml, */*'})
    with urllib.request.urlopen(req,timeout=20) as r:
        raw=r.read(20_000_001)
        if len(raw)>20_000_000: raise ValueError('oversized source')
        return yaml.safe_load(raw)
def entries(doc):
    if isinstance(doc,list): return [x for x in doc if isinstance(x,dict) and 'confs' in x]
    if isinstance(doc,dict):
        if 'confs' in doc:return [doc]
        return [x for v in doc.values() for x in entries(v)]
    return []
def matches(entry,seed):
    names={str(entry.get(k,'')).strip().lower() for k in ('title','dblp')}
    return bool(names & ALIASES.get(seed['id'],{seed['name'].lower()}))
def stamp(value,zone):
    if not value or str(value).strip().upper()=='TBD':return None
    s=str(value).strip(); z=str(zone or 'AoE').strip()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}',s):s+=' 23:59:59'
    try:
        t=dt.datetime.fromisoformat(s)
        if t.tzinfo is None:
            if z.lower()=='aoe': tz=dt.timezone(dt.timedelta(hours=-12))
            elif z in ('PT','PST/PDT'):tz=ZoneInfo('America/Los_Angeles')
            elif z=='UTC':tz=UTC
            elif m:=re.fullmatch(r'UTC\s*([+-])(\d{1,2})(?::?(\d{2}))?',z):
                tz=dt.timezone((1 if m[1]=='+' else -1)*dt.timedelta(hours=int(m[2]),minutes=int(m[3] or 0)))
            else:tz=ZoneInfo(z)
            t=t.replace(tzinfo=tz)
        return t.astimezone(UTC)
    except (ValueError, KeyError, OverflowError):return None
def iso(t):return t.isoformat().replace('+00:00','Z') if t else ''
def date_part(x):return str(x)[:10]
def valid_url(url):return isinstance(url,str) and url.startswith(('https://','http://'))
def normalize_seed(s):
    return {**s,'fullAt':iso(stamp(s['full'],'AoE')),'abstractAt':iso(stamp(s.get('abstract'),'AoE')),'zone':'AoE','source':'初始日期（2026-12-10）'}
def candidate(seed,conf,t):
    zone=conf.get('timezone') or 'AoE'; f=stamp(t.get('deadline'),zone); a=stamp(t.get('abstract_deadline'),zone)
    if not f or (a and a>f):return None
    comment=str(t.get('comment') or '')
    # The dataset is intended for main tracks. Exclude explicitly unrelated deadlines.
    if re.search(r'workshop|tutorial|doctoral|demo\b|industry|short paper|camera.ready|rebuttal|commitment|notification|registration only|findings',comment,re.I):return None
    try: year=int(conf['year'])
    except (ValueError,TypeError,KeyError):return None
    url=conf.get('link')
    if not valid_url(url):return None
    return {**seed,'year':year,'full':date_part(t['deadline']),'abstract':date_part(t['abstract_deadline']) if a else '', 'fullAt':iso(f),'abstractAt':iso(a),'zone':str(zone),'status':'published','url':url,'source':'CCF-Deadlines 聚合数据（需核对官网）','area':seed['area'].split(' · ')[0], 'note':comment or '主会投稿节点'}
def parse_at(x):return dt.datetime.fromisoformat(x.replace('Z','+00:00'))
def shift_date(s,n):
    if not s:return ''
    d=dt.date.fromisoformat(s)
    try:return d.replace(year=d.year+n).isoformat()
    except ValueError:return d.replace(year=d.year+n,day=28).isoformat()
def predict(row,now):
    n=1
    while stamp(shift_date(row['full'],n),'AoE')<=now:n+=1
    f=shift_date(row['full'],n);a=shift_date(row.get('abstract'),n)
    return {**row,'year':row['year']+n,'full':f,'abstract':a,'fullAt':iso(stamp(f,'AoE')),'abstractAt':iso(stamp(a,'AoE')),'zone':'AoE','status':'estimate','source':f"依据 {row['year']} 届日期推算，非正式日期",'area':row['area'].split(' · ')[0], 'note':'按历史投稿日期推算下一届'}
def select(seed,records,now,previous=None):
    base=normalize_seed(seed); candidates=[]
    for entry in records:
        if not matches(entry,seed):continue
        for conf in entry.get('confs',[]):
            if not isinstance(conf,dict):continue
            for t in conf.get('timeline',[]):
                if not isinstance(t,dict):continue
                row=candidate(base,conf,t)
                if row:candidates.append(row)
    # Preserve the last published snapshot on source gaps, without ever elevating estimates.
    if previous and previous.get('status') in ('official','published'):
        candidates.append(previous)
    if base['status']=='official':candidates.append(base)
    # Upstream data should supersede stale local copies for the same round/year.
    upstream=[r for r in candidates if r.get('source','').startswith('CCF-Deadlines') and r is not previous]
    if upstream:
        years={r['year'] for r in upstream if parse_at(r['fullAt'])>now}
        candidates=[r for r in candidates if r in upstream or r['year'] not in years or any(
            (r['year'],r['fullAt'],r['abstractAt'])==(u['year'],u['fullAt'],u['abstractAt'])
            for u in upstream
        )]
    active=[r for r in candidates if parse_at(r['fullAt'])>now]
    if active:
        # For the same date retain explicit initially verified CFP status if identical.
        return min(active,key=lambda r:(parse_at(r['fullAt']),r['status']!='official'))
    # Keep a newer seed planning date if upstream has only older editions.
    if base['status']=='estimate' and parse_at(base['fullAt'])>now:return base
    latest=max([base,*candidates],key=lambda r:parse_at(r['fullAt']))
    return predict(latest,now)
def load_records(seeds):
    def coverage(records):
        return sum(any(matches(e,s) for e in records) for s in seeds)

    try:
        data=entries(fetch(SOURCE))
        if coverage(data)>=MIN_SOURCE_COVERAGE:return data,SOURCE
        print('Aggregate source incomplete; trying GitHub YAML files',file=sys.stderr)
    except Exception as exc:print(f'Aggregate source error: {exc}',file=sys.stderr)
    from concurrent.futures import ThreadPoolExecutor
    def one(s):
        try:
            return entries(fetch(f"{RAW}/{RAW_PATHS[s['id']]}"))
        except Exception as exc:
            print(f"GitHub source error for {s['id']}: {exc}",file=sys.stderr)
            return []
    with ThreadPoolExecutor(max_workers=8) as pool: result=[e for group in pool.map(one,seeds) for e in group]
    if coverage(result)<MIN_SOURCE_COVERAGE:raise RuntimeError('Too few watchlist entries; retain prior snapshot')
    return result,RAW

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,help='offline YAML fixture');p.add_argument('--output',type=Path,default=ROOT/'site/data.json');p.add_argument('--now',help='ISO UTC test date');args=p.parse_args()
    now=parse_at(args.now) if args.now else dt.datetime.now(UTC);seeds=json.loads((ROOT/'scripts/seed.json').read_text())
    try: old=json.loads(args.output.read_text()); previous={r['id']:r for r in old['conferences']}
    except (OSError,ValueError,KeyError):previous={}
    records,source=(entries(yaml.safe_load(args.input.read_text())), 'offline fixture') if args.input else load_records(seeds)
    if not records:raise ValueError('No parsed records; refusing to overwrite snapshot')
    results=[select(s,records,now,previous.get(s['id'])) for s in seeds]
    output={'updatedAt':iso(now),'source':source,'conferences':results}
    args.output.parent.mkdir(parents=True,exist_ok=True);temp=args.output.with_suffix('.tmp');temp.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n');temp.replace(args.output)
    print(f'Synced {len(results)} conferences at {iso(now)} from {source}')
if __name__=='__main__':main()
