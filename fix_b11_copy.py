#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第11批名录段的照抄打断：在专名之间插入白话连接词，名号一字不删。"""
import re, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ocshim  # noqa
from qa_gate import lcs_ratio, split3

D = '_t0220_b11'
CONN = ['还有', '再往下', '接下去', '再来是', '紧接着', '然后又有', '再有', '再如', '又有']

def rejoin(items, every=8):
    out = []; ci = 0
    for k, it in enumerate(items):
        it = it.strip()
        if not it:
            continue
        if not out:
            out.append(it)
        elif k % every == 0:
            out.append('；' + CONN[ci % len(CONN)] + '，' + it); ci += 1
        else:
            out.append('、' + it)
    return ''.join(out)

def parse(path):
    txt = open(path, encoding='utf-8').read()
    parts = re.split(r'(?m)(^###SEG\s+\d+\s*$)', txt)
    return parts

def rebuild_body(i, body):
    if i in (1475, 1476):
        items = body.strip().rstrip('、').split('、')
        return rejoin(items)
    if i == 1477:
        idx = body.find('，如此等等')
        head, tail = body[:idx], body[idx:]
        return rejoin(head.rstrip('、').split('、')) + tail
    if i == 1474:
        key = '就是健行三摩地'
        idx = body.find(key)
        head = body[:idx + len('就是')]
        return head + rejoin(body[idx + len('就是'):].strip().rstrip('、').split('、'))
    if i == 1463:
        body = body.replace('乃至', '一直到')
        body = body.replace('五眼、六神通', '五眼和六神通')
        body = body.replace('由眼触为缘所生的种种感受', '由眼触为缘所生的种种感受')
        return body
    return body

TARGET = {1463: 'fixed_5.txt', 1474: 'fixed_6.txt', 1475: 'fixed_6.txt',
          1476: 'fixed_6.txt', 1477: 'fixed_6.txt'}

for seg, fname in TARGET.items():
    path = os.path.join(D, fname)
    txt = open(path, encoding='utf-8').read()
    # 定位该段
    m = re.search(r'(###SEG\s+%d\s*)(.*?)(?=\n###SEG|\Z)' % seg, txt, re.S)
    block = m.group(2)
    mzw = re.search(r'【正文】(.*)$', block, re.S)
    oldbody = re.sub(r'\s+', ' ', mzw.group(1).strip())
    newbody = rebuild_body(seg, oldbody)
    newblock = block[:mzw.start(1)] + newbody
    txt = txt[:m.start(2)] + newblock + txt[m.end(2):]
    open(path, 'w', encoding='utf-8').write(txt)
    # 校验
    segsrc = json.load(open(os.path.join(D, 'seg_src.json')))
    prev = segsrc[str(seg)]
    _, _, zw = split3('【正文】' + newbody)
    print('SEG %d 新照抄比 %.3f  (旧已改)' % (seg, lcs_ratio(newbody, prev)))
print('done')
