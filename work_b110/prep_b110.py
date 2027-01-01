# -*- coding: utf-8 -*-
"""第110批 prep fix：同型 preview 重复致锚点碰撞（11840↔11841、11843↔11844）修正"""
import json, re, os, math

with open('sutras/t0220.json', 'r', encoding='utf-8') as f:
    st = json.load(f)
parts = []
for ch in st['content']:
    parts.append(ch['chapter']); parts.append(ch['text'])
flat = ''.join(parts).replace('\n', '').replace('\r', '')
flat = re.sub(r'卷\d+', '', flat)

with open('data/modern-translation/t0220.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
trans = data['translations']

SIGNS = ['三藏法師玄奘奉\u3000詔譯', '三藏法師玄奘奉詔譯']

def strip_sign(s):
    for sg in SIGNS:
        s = s.replace(sg, '')
    return s

LO, HI = 14715, 14849
NEXT = HI + 1
idxs = list(range(LO - 1, NEXT + 1))

pos = 0
anchors = {}
fails = []
for i in idxs:
    raw = trans[i]['original_preview'].replace('\n', '').replace('\r', '')
    pv = strip_sign(raw).lstrip('」』')
    p = flat.find(pv, pos)
    if p < 0:
        for sg in SIGNS:
            si = raw.find(sg)
            if si >= 0:
                p = flat.find(raw[:si], pos)
                if p >= 0:
                    break
        if p < 0:
            for L in (60, 50, 40, 30, 25, 20, 15):
                p = flat.find(pv[:L], pos)
                if p >= 0:
                    break
    # 碰撞修正：同一 preview 重复时，后段须从前段锚点之后继续找
    if p >= 0 and (i - 1) in anchors and p <= anchors[i - 1]:
        p2 = flat.find(pv, anchors[i - 1] + 1)
        if p2 > anchors[i - 1]:
            p = p2
    if p < 0:
        fails.append(i)
        continue
    anchors[i] = p
    pos = p

print('anchors:', len(anchors), '/', len(idxs), 'fails:', fails)
segs = {}
for i in range(LO, NEXT):
    if i in anchors and (i + 1) in anchors:
        segs[i] = flat[anchors[i]:anchors[i + 1]]

zero = [i for i, v in segs.items() if len(v) == 0]
print('seg count:', len(segs), 'zero:', zero)
lens = [len(v) for v in segs.values()]
print('len min/max/avg:', min(lens), max(lens), sum(lens) // len(lens))
short = [(i, len(v)) for i, v in segs.items() if len(v) < 50]
print('short(<50):', short)

order = sorted(segs.keys())
per = math.ceil(len(order) / 6)
for k in range(6):
    grp = order[k * per:(k + 1) * per]
    if not grp:
        continue
    lines = [f'###SEG {i}\n{segs[i]}' for i in grp]
    with open(f'work_b110/chunk_{k+1}.txt', 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(lines))
    print(f'chunk_{k+1}.txt: SEG {grp[0]}-{grp[-1]} ({len(grp)}段, {sum(len(segs[i]) for i in grp)}字)')

with open('work_b110/segs_b110.json', 'w', encoding='utf-8') as f:
    json.dump({str(k): v for k, v in segs.items()}, f, ensure_ascii=False)
print('saved')
