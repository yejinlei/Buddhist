# -*- coding: utf-8 -*-
"""第87批闸门预检（t0220 段 15390-15524）"""
import json, re, os, sys
from difflib import SequenceMatcher

try:
    from opencc import OpenCC
    cc = OpenCC('t2s')
    def to_simp(s):
        return cc.convert(s)
    HAS_CC = True
except Exception:
    cc = None
    HAS_CC = False
    _H2S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'hant2simp_full.json'), encoding='utf-8'))
    _PROTECT = set('乾颰埵婆婆')
    def to_simp(s):
        return ''.join(_H2S.get(c, c) for c in s)
    def _is_trad(c):
        return (c not in _PROTECT) and (_H2S.get(c, c) != c)

WORK = os.path.dirname(os.path.abspath(__file__))
LO, HI = 15390, 15524

segs_orig = json.load(open(os.path.join(WORK, 'segs_b115.json'), encoding='utf-8'))
segs_orig = {int(k): v for k, v in segs_orig.items()}

parsed = {}
for n in range(1, 7):
    fp = os.path.join(WORK, f'out_{n}.txt')
    if not os.path.exists(fp):
        print(f'[MISSING FILE] {fp}')
        continue
    txt = open(fp, encoding='utf-8').read()
    blocks = re.split(r'(?m)^###SEG\s+(\d+)\s*$', txt)
    for k in range(1, len(blocks), 2):
        sid = int(blocks[k])
        body_txt = blocks[k+1]
        mt = re.search(r'【小标题】(.*?)(?=【义解】)', body_txt, re.S)
        if not mt:
            mt = re.search(r'^\s*【([^】]+)】\s*$(?=\s*【义解】)', body_txt, re.S | re.M)
            if mt: mt = re.search(r'^\s*【([^】]+)】', body_txt, re.M)
        my = re.search(r'【义解】(.*?)(?=【正文】)', body_txt, re.S)
        mb = re.search(r'【正文】(.*)$', body_txt, re.S)
        if not (mt and my and mb):
            print(f'[FORMAT FAIL] seg {sid} in out_{n}.txt')
            continue
        title = mt.group(1).strip()
        yijie = my.group(1).strip()
        body = mb.group(1).strip()
        modern = f'【小标题】{title}\n【义解】{yijie}\n【正文】{body}'
        parsed[sid] = dict(title=title, yijie=yijie, body=body, modern=modern)

print(f'parsed {len(parsed)} segs, expected {HI-LO+1}')
missing = [i for i in range(LO, HI+1) if i not in parsed]
extra = [i for i in parsed if i < LO or i > HI]
print(f'MISS: {missing}')
print(f'OUT-OF-RANGE: {extra}')

TALK = ('此段','本段','这一段','这段','承接','接下来','这里','上文','下文','此处')
PH_RE = re.compile(r'(第\d+段|白话译文|经义第|正文第)')
SIGN = '三藏法師玄奘奉'

def norm(s):
    s = to_simp(s)
    return re.sub(r'[^\u4e00-\u9fff]', '', s)

def lcs_ratio(a, b):
    if len(a) < 10 or len(b) < 10: return None
    m = SequenceMatcher(None, b, a, autojunk=False).find_longest_match(0, len(b), 0, len(a))
    return m.size / len(b)

def lcs_len(a, b):
    if len(a) < 10 or len(b) < 10: return 0
    m = SequenceMatcher(None, b, a, autojunk=False).find_longest_match(0, len(b), 0, len(a))
    return m.size

flags = {k: [] for k in ['COPY','SUS','EMPTY','TALK','PH','TRAD','SIGN','DUPL_TITLE']}
ratios = {}
adj_lcs = {}

sids = sorted(parsed.keys())
seen_titles = {}
for sid in sids:
    t = parsed[sid]['title']
    if t in seen_titles:
        flags['DUPL_TITLE'].append(f'{sid} 与 {seen_titles[t]} 标题「{t}」')
    else:
        seen_titles[t] = sid

for sid in sids:
    p = parsed[sid]
    orig = segs_orig[sid]
    body_n = norm(p['body'])
    orig_n = norm(orig)
    yj = p['yijie']
    if len(body_n) < 20:
        flags['EMPTY'].append(f'{sid} body={len(body_n)}')
    r = lcs_ratio(body_n, orig_n)
    ratios[sid] = r
    if r is not None:
        if r > 0.6: flags['COPY'].append(f'{sid} ratio={r:.3f}')
        elif r > 0.4: flags['SUS'].append(f'{sid} ratio={r:.3f}')
    if yj[:2] in TALK or '相关内容' in yj or '承上启下' in yj:
        flags['TALK'].append(f'{sid} yijie: {yj[:20]}')
    if PH_RE.search(p['title']):
        flags['PH'].append(f'{sid} title={p["title"]}')
    if HAS_CC:
        trad_hits = [c for c in set(p['modern']) if cc.convert(c) != c]
    else:
        trad_hits = [c for c in set(p['modern']) if _is_trad(c)]
    if trad_hits:
        flags['TRAD'].append(f'{sid} 繁体: {"".join(trad_hits[:8])}')
    if SIGN in p['modern'] or '奉詔譯' in p['modern'] or '奉　詔' in p['modern']:
        flags['SIGN'].append(f'{sid} 题署残留')

for i in range(len(sids)-1):
    a, b = sids[i], sids[i+1]
    la = lcs_len(norm(parsed[a]['body']), norm(parsed[b]['body']))
    if la > 30: adj_lcs[f'{a}-{b}'] = la

yj_head = {}
for sid in sids:
    h = norm(parsed[sid]['yijie'])[:20]
    if h in yj_head: adj_lcs[f'yijie {yj_head[h]}-{sid}'] = len(h)
    else: yj_head[h] = sid

print('\n===== 闸门判据计数 =====')
total = 0
for k, v in flags.items():
    print(f'{k}: {len(v)}')
    for x in v[:20]: print('   ', x)
    total += len(v)
print(f'ADJ_LCS(>30): {len(adj_lcs)}')
for k, v in sorted(adj_lcs.items(), key=lambda x: -x[1])[:25]:
    print(f'    {k}: {v}')

rs = [r for r in ratios.values() if r is not None]
print(f'\n照抄比: max={max(rs):.4f} mean={sum(rs)/len(rs):.4f}')

out = {str(sid): parsed[sid] for sid in sids}
json.dump(out, open(os.path.join(WORK, 'parsed_b115.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(f'saved parsed_b115.json ({len(out)} segs)')
sys.exit(1 if total > 0 or adj_lcs else 0)
