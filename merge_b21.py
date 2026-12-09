#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第21批写回：更新 data/modern-translation/t0220.json 的 2700-2834 段，段数与 original_preview 零回退"""
import json, re, os
WD = os.path.dirname(os.path.abspath(__file__))
A, B = 2700, 2834
TOTAL = 16274

final = json.load(open(os.path.join(WD,'_t0220_b21_final.json'), encoding='utf-8'))
path = os.path.join(WD,'data/modern-translation/t0220.json')
d = json.load(open(path, encoding='utf-8'))
t = d['translations']
assert len(t) == TOTAL, len(t)

bak = os.path.join(WD,'_t0220_backup_before_b21.json')
if not os.path.exists(bak):
    json.dump(d, open(bak,'w',encoding='utf-8'), ensure_ascii=False)
    print('backup written:', bak)
t0 = json.load(open(bak, encoding='utf-8'))['translations']

def split3(m):
    ti = re.search(r'【小标题】(.*?)(?=【|$)', m, re.S)
    yi = re.search(r'【义解】(.*?)(?=【|$)', m, re.S)
    bo = re.search(r'【正文】(.*)$', m, re.S)
    return (ti.group(1).strip() if ti else '', yi.group(1).strip() if yi else '', bo.group(1).strip() if bo else '')

n = 0; pv_bad = []
for i in range(A, B+1):
    k = str(i)
    if k not in final: print('MISSING', i); continue
    content = final[k].strip()
    title, yj, body = split3(content)
    assert title and yj and body, ('STRUCT', i)
    if t0[i]['original_preview'] != t[i]['original_preview']:
        pv_bad.append(i)
    t[i]['modern'] = content
    t[i]['yijie'] = yj
    n += 1

print('updated:', n, ' preview_changed:', pv_bad)
assert len(t) == TOTAL
# 备份内其它字段一致性
json.dump(d, open(path,'w',encoding='utf-8'), ensure_ascii=False)
print('written', path, os.path.getsize(path))

# 读回校验
d2 = json.load(open(path, encoding='utf-8'))
t2 = d2['translations']
print('readback 段数:', len(t2))
print('readback 2700 modern head:', t2[2700]['modern'][:60].replace('\n','|'))
print('readback 2834 modern head:', t2[2834]['modern'][:60].replace('\n','|'))
print('readback 2699 preview unchanged vs bak:', t2[2699]['original_preview'] == t0[2699]['original_preview'])
print('readback 2835 preview unchanged vs bak:', t2[2835]['original_preview'] == t0[2835]['original_preview'])
