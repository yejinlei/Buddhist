#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json,re,sys
from collections import Counter
BASE='/home/user/workspace/13511660557912876654/buddhist-ontology'
A,B=5535,5669
H2S=json.load(open(f'{BASE}/data/hant2simp_full.json'))
WHITE=set('乾颰吒嚧菴闥薩訶怛醯邬鄔埵嚩')
def to_simp(t): return ''.join(H2S.get(c,c) for c in t)
def hanzi(t): return re.sub(r'[^\u4e00-\u9fff]','',t)
def lcsub(a,b):
    if not a or not b: return 0
    prev=[0]*(len(b)+1); best=0
    for i in range(1,len(a)+1):
        cur=[0]*(len(b)+1); ai=a[i-1]
        for j in range(1,len(b)+1):
            if ai==b[j-1]:
                v=prev[j-1]+1; cur[j]=v
                if v>best: best=v
        prev=cur
    return best
def parse(path):
    segs={}; txt=open(path,encoding='utf-8').read()
    parts=re.split(r'^###SEG\s+(\d+)\s*$',txt,flags=re.M)
    for k in range(1,len(parts),2):
        num=int(parts[k]); body=parts[k+1]
        m_t=re.search(r'【小标题】\s*(.*)',body)
        m_y=re.search(r'【义解】\s*(.*)',body)
        m_z=re.search(r'【正文】\s*([\s\S]*)',body)
        segs[num]={'title':(m_t.group(1).strip() if m_t else ''),
                   'yijie':(m_y.group(1).strip().split('\n')[0].strip() if m_y else ''),
                   'body':(m_z.group(1).strip() if m_z else '')}
    return segs
alld={}
tag=sys.argv[1] if len(sys.argv)>1 else 'fixed'
for i in range(1,7):
    alld.update(parse(f'{BASE}/_t0220_b42/{tag}_{i}.txt'))
print('解析段数:',len(alld))
PLACEHOLDER=re.compile(r'(性相空义|法义开演|香花灯涂|大众围绕|三摩地行相|受持福报|菩萨行位|双林入灭|经文|般若法门|功德益|供养法|圣众云集|十地道|佛涅槃)\s*[:：]?\s*\d+')
TALK=['此段','本段','这一段','此处','承接上文','这是前分中的一节','下文','上文','接下来','下面','以下']
src=json.load(open(f'{BASE}/_t0220_srctext_v3.json'))
copy=[];half=[];empty=[];miss=[];struct=[]
for i in range(A,B+1):
    s=alld.get(i)
    if not s: miss.append(i); continue
    if not s['title'] or not s['yijie'] or not s['body']: struct.append(i)
    b=hanzi(s['body'])
    if len(b)<20: empty.append(i)
    a1=hanzi(to_simp(src[i])); b1=hanzi(to_simp(s['body']))
    if a1:
        r=lcsub(a1,b1)/len(a1)
        if r>0.6: copy.append((i,round(r,3)))
        elif r>0.42: half.append((i,round(r,3)))
print('缺失:',miss,'| 结构残缺:',struct)
print('空正文:',empty)
print('照抄(>0.6):',copy)
print('半译(0.42-0.6):',half)
talk=[(i,alld[i]['yijie'][:24]) for i in range(A,B+1) if i in alld and any(alld[i]['yijie'].startswith(t) for t in TALK)]
print('套话起头:',talk)
trad=[]
for i in range(A,B+1):
    if i not in alld: continue
    for f in ('title','yijie','body'):
        hit=[ch for ch in alld[i][f] if ch in H2S and ch not in WHITE and H2S[ch]!=ch]
        if hit: trad.append((i,f,hit[:4]))
print('繁体残留:',trad[:20],'共',len(trad))
PH=[(i,alld[i]['title']) for i in range(A,B+1) if i in alld and PLACEHOLDER.search(alld[i]['title'])]
print('占位式标题:',PH)
tc=Counter(alld[i]['title'] for i in range(A,B+1) if i in alld)
dup={k:v for k,v in tc.items() if v>1}
print('批内重复标题:',dup)
badlen=[(i,len(alld[i]['title'])) for i in range(A,B+1) if i in alld and not(4<=len(alld[i]['title'])<=16)]
print('标题长度越界:',badlen)
yc=Counter(alld[i]['yijie'][:20] for i in range(A,B+1) if i in alld)
print('义解前20字重复组:',{k:v for k,v in yc.items() if v>1})
trans=json.load(open(f'{BASE}/data/modern-translation/t0220.json'))['translations']
existing=set()
for idx,seg in enumerate(trans):
    if A<=idx<=B: continue
    m=re.search(r'【小标题】\s*(.*)',seg.get('modern',''))
    if m: existing.add(m.group(1).strip())
clash=[(i,alld[i]['title']) for i in range(A,B+1) if i in alld and alld[i]['title'] in existing]
print('与全经既有标题冲突:',clash)
