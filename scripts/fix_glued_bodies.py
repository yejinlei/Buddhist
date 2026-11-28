#!/usr/bin/env python3
"""修复两类结构性损坏（依据 44d0ed2f 的父提交 be5fec22 恢复每段标题）：

A 类“标题粘连正文、【正文】为空”：
    【小标题】{标题}{正文} 【义解】{真义解} 【正文】(空)
  -> 【小标题】{标题} 【义解】{真义解} 【正文】{正文}

B 类“义解被套话占据、真义解落到【正文】”：
    【小标题】{标题}{正文} 【义解】此段叙说{标题}{正文}相关内容。 【正文】{真义解}
  -> 【小标题】{标题} 【义解】{真义解} 【正文】{正文}
"""
import json,re,os,sys

def fld(m,tag,nxt):
    mt=re.search(rf'【{tag}】(.*?)(?=【{nxt}】|$)',m,re.S)
    return mt.group(1).strip() if mt else ''

def process(tid, base, oldroot, snaproot):
    p=os.path.join(oldroot,f'{tid}.json')
    if not os.path.exists(p): return None
    old=json.load(open(p))
    cur=json.load(open(os.path.join(snaproot,f'{tid}.json')))
    ots=[]
    for x in old.get('translations',[]):
        mt=re.match(r'【(.+?)】',x.get('modern',''))
        ots.append(mt.group(1).strip() if mt else None)
    ts=cur['translations']
    if len(ots)!=len(ts): return None
    out=[]; na=nb=0
    for i,x in enumerate(ts):
        m=x['modern']
        title=fld(m,'小标题','义解'); yj=fld(m,'义解','正文'); body=fld(m,'正文','__END__')
        O=ots[i]
        if len(body)<10 and O and title.startswith(O) and len(title)>len(O):
            nb2=title[len(O):].strip()
            if len(nb2)>=3:
                m=f'【小标题】{O}\n【义解】{yj}\n【正文】{nb2}'; na+=1
        elif yj.startswith('此段叙说') and len(body)>=12 and O and title.startswith(O) and len(title)>len(O)+1:
            nb2=title[len(O):].strip()
            if len(nb2)>=3:
                m=f'【小标题】{O}\n【义解】{body}\n【正文】{nb2}'; nb+=1
        out.append({'original_preview':x['original_preview'],'modern':m,'section':x.get('section','')})
    cur['translations']=out
    return cur, na, nb

if __name__=='__main__':
    base='data/modern-translation'; oldroot=sys.argv[1]; snaproot=sys.argv[2]; tids=json.load(open(sys.argv[3]))
    fa=fb=0; n=0
    for tid in tids:
        r=process(tid,base,oldroot,snaproot)
        if not r: continue
        cur,na,nb=r
        if na+nb==0: continue
        json.dump(cur,open(os.path.join(base,f'{tid}.json'),'w'),ensure_ascii=False,indent=2)
        fa+=na; fb+=nb; n+=1
    print(f'处理 {n} 部：A类修复 {fa} 段，B类修复 {fb} 段')
