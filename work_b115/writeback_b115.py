# -*- coding: utf-8 -*-
"""第115批写回主库"""
import json, shutil, os
WORK = os.path.dirname(os.path.abspath(__file__))
LO, HI = 15390, 15524

with open('data/modern-translation/t0220.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
trans = data['translations']
print(f'before: {len(trans)}')
assert len(trans) == 16274
shutil.copy('data/modern-translation/t0220.json', os.path.join(WORK, 't0220_b115_backup.json'))

parsed = json.load(open(os.path.join(WORK, 'parsed_b115.json'), encoding='utf-8'))
assert len(parsed) == 135
fails = []
for sid_s, p in parsed.items():
    sid = int(sid_s)
    op = trans[sid].get('original_preview', '')
    os_ = trans[sid].get('section', '')
    trans[sid]['modern'] = p['modern']
    trans[sid]['yijie'] = p['yijie']
    if trans[sid]['original_preview'] != op: fails.append(f'{sid} preview 回退')
    if trans[sid].get('section') != os_: fails.append(f'{sid} section 回退')
assert not fails, fails
data['translations'] = trans
with open('data/modern-translation/t0220.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print(f'after: {len(trans)} segs, updated {HI-LO+1} ({LO}-{HI})')
print('size:', os.path.getsize('data/modern-translation/t0220.json'))
