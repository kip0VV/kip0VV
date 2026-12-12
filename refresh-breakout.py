"""Render one brick per calendar day with verified author commits."""
import argparse, concurrent.futures, json, os, subprocess, tempfile
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from math import cos, sin, pi, hypot, log2
from pathlib import Path
from random import Random
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from PIL import Image, ImageDraw, ImageFilter

TZ=timezone(timedelta(hours=5))
TODAY=datetime.now(TZ).date()
START=TODAY-timedelta(days=TODAY.weekday()+7*52)
LOGIN='kip0vv'
W,H=960,222

def github():
    api='https://api.github.com/search/commits'
    headers={'Accept':'application/vnd.github+json','User-Agent':'kip0VV-profile-breakout','X-GitHub-Api-Version':'2022-11-28'}
    if token:=os.getenv('GH_TOKEN'):
        headers['Authorization']='Bearer '+token
    def results(lo,hi):
        def get(page):
            params=urlencode({'q':f'author:{LOGIN} author-date:{lo}..{hi}','sort':'author-date','order':'asc','per_page':100,'page':page})
            with urlopen(Request(api+'?'+params,headers=headers),timeout=30) as f:
                out=json.load(f)
            if out['incomplete_results']: raise RuntimeError('Incomplete GitHub search; keeping last good render.')
            return out
        first=get(1);total=first['total_count']
        if total>1000:
            if lo==hi: raise RuntimeError('Search limit exceeded in one day.')
            mid=lo+(hi-lo)//2
            return results(lo,mid)+results(mid+timedelta(days=1),hi)
        return first['items']+[c for page in range(2,(total+99)//100+1) for c in get(page)['items']]
    records={}
    for c in results(START-timedelta(days=1),TODAY+timedelta(days=1)):
        if (c.get('author') or {}).get('login','').casefold()!=LOGIN: continue
        if c.get('repository',{}).get('full_name','').casefold()=='kip0vv/kip0vv': continue
        dt=datetime.fromisoformat(c['commit']['author']['date']).astimezone(TZ).date()
        if START<=dt<=TODAY: records[c['sha']]=dt
    return Counter(records.values())

def gitverse():
    import hashlib
    cfg=json.loads(Path('gitverse-sources.json').read_text())
    identities=set(cfg['author_fingerprints'])
    def scan(item):
        repo,branch=item
        if not all(s and not s.startswith('-') for s in item): raise ValueError('Invalid source')
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['git','clone','--quiet','--bare','--filter=blob:none','--single-branch','--no-tags','--branch',branch,'https://gitverse.ru/'+repo+'.git',tmp],check=True,timeout=85,env={**os.environ,'GIT_TERMINAL_PROMPT':'0'})
            lines=subprocess.check_output(['git','-C',tmp,'log','--format=%H%x09%ae%x09%aI'],text=True,timeout=35)
        found={}
        for ln in lines.splitlines():
            sha,email,raw=ln.split('\t',2)
            if hashlib.sha256(email.strip().casefold().encode()).hexdigest() not in identities: continue
            dt=datetime.fromisoformat(raw).astimezone(TZ).date()
            if START<=dt<=TODAY: found[sha]=dt
        return found
    records={}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for commits in pool.map(scan,cfg['sources']): records.update(commits)
    return Counter(records.values())

def render(counts, path):
    from sim import run
    run(counts, START, TODAY, path)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('provider',choices=['github','gitverse']);p.add_argument('--out',type=Path,default=Path('breakout.gif'))
    a=p.parse_args()
    render(github() if a.provider=='github' else gitverse(),a.out)
