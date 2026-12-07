#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第12批(1485-1619)合并 + 真译闸门 + 写回 t0220.json"""
import json, os, re, glob, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ocshim  # noqa
from qa_gate import judge_segment, split3, norm

WD = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(WD, '_t0220_b12')
A, B = 1485, 1619

def parse_fixed(path):
    txt = open(path, encoding='utf-8').read()
    parts = re.split(r'(?m)^###SEG\s+(\d+)\s*$', txt)
    out = {}
    it = iter(parts[1:])
    for num, body in zip(it, it):
        num = int(num)
        m_sub = re.search(r'【小标题】(.+)', body)
        m_yj = re.search(r'【义解】(.+)', body)
        m_zw = re.search(r'【正文】(.+)', body, re.S)
        sub = m_sub.group(1).strip() if m_sub else ''
        yj = m_yj.group(1).strip() if m_yj else ''
        zw = re.sub(r'\s+', ' ', m_zw.group(1).strip()) if m_zw else ''
        out[num] = [sub, yj, zw]
    return out

merged = {}
dups = []
for f in sorted(glob.glob(os.path.join(D, 'fixed_*.txt'))):
    for k, v in parse_fixed(f).items():
        if k in merged:
            dups.append(k)
        merged[k] = v
print('parsed:', len(merged), 'dups:', dups)
want = list(range(A, B + 1))
missing = [i for i in want if i not in merged]
extra = [i for i in merged if i not in want]
print('missing:', missing, 'extra:', extra)

from opencc import OpenCC
_cc = OpenCC('t2s')
_PROT = set('乾颰埵婆婆')
def simp(s):
    return ''.join(c if c in _PROT else _cc.convert(c) for c in s)

def clean_tishu(s):
    s = re.sub(r'[（(〔「『]*三藏法师玄奘奉\s*诏译[）)〕」』。，、]*', '', s)
    s = re.sub(r'三藏法师玄奘奉\s*诏译[。，、]?', '', s)
    s = re.sub(r'三藏法师玄奘奉\s*[　　 ]*诏?译[。，、]?', '', s)
    s = re.sub(r'\s{2,}', ' ', s)
    return s.strip()

segsrc = {int(k): v for k, v in json.load(open(os.path.join(D, 'seg_src.json'))).items()}

# 结构检查
if missing or extra or dups:
    print('!! 结构失败，先修结构')
    sys.exit(1)

# 全经既有标题（本批之外），用于唯一性检查
_p = os.path.join(WD, 'data/modern-translation/t0220.json')
_alldata = json.load(open(_p, encoding='utf-8'))
_allt = _alldata['translations']
assert len(_allt) == 16274, len(_allt)
used = set()
for j, s in enumerate(_allt):
    if j in set(want):
        continue
    m = re.search(r'【小标题】(.*?)(?=\n【|$)', s.get('modern', ''))
    if m:
        used.add(m.group(1).strip())

agg = dict(COPY=0, SUS=0, EMPTY=0, TALK=0, PH=0, TRAD=0)
titles = {}
defects = []
renamed = []
for i in want:
    sub, yj, zw = merged[i]
    sub = simp(clean_tishu(sub)).strip().rstrip('。')
    yj = simp(clean_tishu(yj)).strip()
    zw = simp(clean_tishu(zw)).strip()
    # 标题唯一化（对全经去重）
    cand = sub
    if cand in used or cand in titles:
        base = sub[:12]
        for suf in ['之二', '之别', '之三', '之余', '之相', '之门', '之辨', '之观', '之上', '之下']:
            c2 = base + suf
            if len(c2) <= 16 and c2 not in used and c2 not in titles:
                cand = c2
                renamed.append((i, sub, cand)); break
    if cand in used or cand in titles:
        c2 = (sub[:10] + '第%d' % i)
        if c2 not in used and c2 not in titles:
            cand = c2; renamed.append((i, sub, cand))
    sub = cand
    used.add(sub); titles.setdefault(sub, []).append(i)
    merged[i] = [sub, yj, zw]
    modern = '【小标题】%s\n【义解】%s\n【正文】%s' % (sub, yj, zw)
    fl, lr = judge_segment({'modern': modern, 'original_preview': segsrc[i]})
    for k in agg:
        if k in fl:
            agg[k] += 1
    if fl:
        defects.append((i, fl, round(lr, 3) if lr else None, sub))

dups_t = {t: v for t, v in titles.items() if len(v) > 1}
print('\n===== 第12批 %d-%d 闸门 =====' % (A, B))
for k, name in [('COPY', '照抄未译'), ('SUS', '半译可疑'), ('EMPTY', '空正文'),
                ('TALK', '模板义解'), ('PH', '占位标题'), ('TRAD', '繁体残留')]:
    print('  %-6s: %d' % (name, agg[k]))
print('  dup titles:', dups_t)
print('  renamed:', renamed)
print('  缺陷段:', defects[:30])

# 追加检查：小标题长度、义解套话、简体
sub_len_bad = [i for i in want if not (4 <= len(merged[i][0]) <= 16)]
talk_bad = [i for i in want if merged[i][1][:2] in ('此段','本段','这一','此处','承接')]
print('  小标题长度越界:', sub_len_bad)
print('  义解套话起头:', talk_bad)
if defects or dups_t or sub_len_bad or talk_bad:
    print('\n!! 闸门未通过，未写回'); sys.exit(1)

# 写回
p = os.path.join(WD, 'data/modern-translation/t0220.json')
data = json.load(open(p, encoding='utf-8'))
t = data['translations']
assert len(t) == 16274, len(t)
for i in want:
    sub, yj, zw = merged[i]
    t[i]['modern'] = '【小标题】%s\n【义解】%s\n【正文】%s' % (sub, yj, zw)
    t[i]['yijie'] = yj
json.dump(data, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
print('\nWRITTEN t0220.json segs %d-%d, size %d' % (A, B, os.path.getsize(p)))
