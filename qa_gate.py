#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qa_gate.py  ——  白话译文"真译闸门"

用途：可复现地判定每部经、每一段是否**真正译成了白话**，而不是把原文
繁转简照抄、或用模板句充数。任何人用同一条命令都能得到同一份数字。

判据（5 项，均只读 data/modern-translation/*.json）：
  1) 照抄检测 : 正文与原文段首(original_preview) 的【最长连续公共子串】占原文比例 > COPY_TH
                —— 照抄段落会有几十字的连续重合；真译只有"舍卫国"这类几字专名。
  2) 空正文   : 正文清洗后 < MIN_BODY 字
  3) 模板义解 : 【义解】以套话词起头，或含"叙说……相关内容"式固定填充
  4) 占位标题 : 【小标题】含"第N段/白话译文/经义第/正文第"
  5) 繁体残留 : modern 含可转简的繁体字（音译白名单外）

判据有效性（对照已知样本 median LCS）：
  照抄 t0150a = 0.989 ；真译 t0398 = 0.149 / t0287 = 0.138 / t0002 = 0.106

用法： python3 qa_gate.py [文件数上限]
输出： 控制台汇总 + qa_report.md
"""
import json, re, os, sys, glob, statistics
from difflib import SequenceMatcher
from opencc import OpenCC

COPY_TH = 0.6
SUS_LO, SUS_HI = 0.4, 0.6
MIN_BODY = 20

# 咒语/音译高频字：命中占比高即视为咒语段，不参与照抄判定；也不判繁体
MANTRA = set('唵嚩訶闍怛醯咩吒弭伽戌吽惹囉鉢捺瑟拏枳翳鑁誐怛佉祛娑嚧𭔞𤙖'
             '阿鼻盧遮那毘鉢囉僧羯么訖哩乞灑跋囇禰鑠含憾屹哩扇帝禰尾爾係迦葉')
# 音译字保护：这些字即使 opencc 能转，也按规范保留
PROTECT = set('乾颰埵婆婆')

_cc = OpenCC('t2s')
_trad_cache = {}


def is_trad_char(c):
    r = _trad_cache.get(c)
    if r is None:
        r = (c not in PROTECT) and (_cc.convert(c) != c)
        _trad_cache[c] = r
    return r


def norm(s):
    return re.sub(r'[^\u4e00-\u9fff]', '', _cc.convert(s))


def split3(modern):
    t = re.search(r'【小标题】(.*?)(?=【|$)', modern, re.S)
    y = re.search(r'【义解】(.*?)(?=【|$)', modern, re.S)
    b = re.search(r'【正文】(.*)$', modern, re.S)
    return ((t.group(1).strip() if t else ''),
            (y.group(1).strip() if y else ''),
            (b.group(1).strip() if b else ''))


def lcs_ratio(body, prev):
    b = norm(body); p = norm(prev)
    if len(b) < 10 or len(p) < 10:
        return None
    m = SequenceMatcher(None, p, b, autojunk=False).find_longest_match(0, len(p), 0, len(b))
    return m.size / len(p)


TALK = ('此段', '本段', '这一段', '这段', '承接', '接下来', '这里', '上文', '下文', '此处')


def judge_segment(s):
    modern = s.get('modern', '')
    prev = s.get('original_preview', '')
    title, yj, body = split3(modern)
    blen = len(norm(body))
    pn = norm(prev)
    is_mantra = bool(pn) and (sum(1 for c in pn if c in MANTRA) > len(pn) * 0.3)
    lr = lcs_ratio(body, prev)
    flags = []
    if blen < MIN_BODY:
        flags.append('EMPTY')
    if lr is not None and not is_mantra:
        if lr > COPY_TH:
            flags.append('COPY')
        elif SUS_LO < lr <= SUS_HI:
            flags.append('SUS')
    if yj[:2] in TALK or '相关内容' in yj or '承上启下' in yj:
        flags.append('TALK')
    if re.search(r'(第\d+段|白话译文|经义第|正文第)', title):
        flags.append('PH')
    if any(is_trad_char(c) for c in set(modern)):
        flags.append('TRAD')
    return flags, lr


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    files = sorted(glob.glob('data/modern-translation/*.json'))
    if limit:
        files = files[:limit]
    rows = []
    agg = dict(segs=0, COPY=0, SUS=0, EMPTY=0, TALK=0, PH=0, TRAD=0)
    for i, f in enumerate(files):
        tid = os.path.basename(f)[:-5]
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            rows.append((tid, -1, -1, -1, -1, -1, -1, -1)); continue
        tr = d.get('translations', []) or d.get('segments', [])
        cnt = dict(COPY=0, SUS=0, EMPTY=0, TALK=0, PH=0, TRAD=0)
        for s in tr:
            fl, _ = judge_segment(s)
            for k in cnt:
                if k in fl:
                    cnt[k] += 1
        n = len(tr)
        agg['segs'] += n
        for k in cnt:
            agg[k] += cnt[k]
        rows.append((tid, n, cnt['EMPTY'], cnt['COPY'], cnt['SUS'], cnt['TALK'], cnt['PH'], cnt['TRAD']))
        if (i + 1) % 200 == 0:
            print(f'... 已扫 {i+1}/{len(files)}', flush=True)

    # 元组列索引：0=tid,1=段数,2=EMPTY,3=COPY,4=SUS,5=TALK,6=PH,7=TRAD
    IDX = {'EMPTY': 2, 'COPY': 3, 'SUS': 4, 'TALK': 5, 'PH': 6, 'TRAD': 7}
    rows.sort(key=lambda r: (r[3] if r[3] > 0 else 0), reverse=True)
    print('\n===== 全库真译闸门基线 =====')
    print(f'部数 {len(rows)}  总段数 {agg["segs"]}')
    for k, name in [('COPY', '照抄未译'), ('SUS', '半译可疑'), ('EMPTY', '空正文'),
                    ('TALK', '模板义解'), ('PH', '占位标题'), ('TRAD', '繁体残留')]:
        pct = round(100 * agg[k] / agg['segs'], 2) if agg['segs'] else 0
        nfile = sum(1 for r in rows if r[IDX[k]] > 0)
        print(f'  {name:6s}: {agg[k]:7d} 段 ({pct}%)  涉及 {nfile} 部')

    with open('qa_report.md', 'w', encoding='utf-8') as w:
        w.write('# 白话译文·真译闸门报告\n\n')
        w.write(f'- 扫描部数：**{len(rows)}**，总段数：**{agg["segs"]}**\n')
        w.write(f'- 判据：正文与原文最长连续公共子串占比 > {COPY_TH} 判"照抄未译"\n\n')
        w.write('## 全库汇总\n\n| 缺陷 | 段数 | 占比 | 涉及部数 |\n|---|---:|---:|---:|\n')
        for k, name in [('COPY', '照抄未译'), ('SUS', '半译可疑'), ('EMPTY', '空正文'),
                        ('TALK', '模板义解'), ('PH', '占位标题'), ('TRAD', '繁体残留')]:
            pct = round(100 * agg[k] / agg['segs'], 2) if agg['segs'] else 0
            nfile = sum(1 for r in rows if r[IDX[k]] > 0)
            w.write(f'| {name} | {agg[k]} | {pct}% | {nfile} |\n')
        w.write('\n## 照抄最严重的 60 部\n\n| 经号 | 段数 | 空正文 | 照抄未译 | 半译可疑 | 模板义解 | 占位 | 繁体 |\n|---|---:|---:|---:|---:|---:|---:|---:|\n')
        for r in rows[:60]:
            w.write('| ' + ' | '.join(str(x) for x in r) + ' |\n')
    print('\n报告已写入 qa_report.md')


if __name__ == '__main__':
    main()
