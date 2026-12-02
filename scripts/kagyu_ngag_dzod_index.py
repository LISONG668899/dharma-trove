#!/usr/bin/env python3
"""由 scripts/sources/kagyu-ngag-dzod-toc.json 生成 docs/噶举密咒藏/index.md 的各卷篇目。

BDRC 对 W3CN3118（五卷本，计算机录入）未做大纲，篇目由各篇题名页“……བཞུགས་སོ”辑出，
页码即扫描图号，链接用 pg= 跳到该图。护法卷中烟焰母、长寿五姊妹两组法类以 li.h / li.sub 显示。
在仓库根目录运行；保留页面原有的简介与“文献来源”。
"""
import html, json, re

ZH = '噶举密咒藏'
D = json.load(open('scripts/sources/kagyu-ngag-dzod-toc.json', encoding='utf-8'))
DIG = str.maketrans('0123456789', '༠༡༢༣༤༥༦༧༨༩')
BASE = {n: f"I3CN{3129 + n}" for n in range(1, 6)}
FUNC = ['ཀ', 'ཁ', 'ག', 'ང', 'ཅ']
e = html.escape
SHAD = lambda t: t if t.endswith(('།', '༔')) else t + '།'
THEME = {1: '缘起·度母长寿·上师供·喜金刚·无我母', 2: '喜金刚部族总集·胜乐', 3: '佛颅·大幻化母·金刚四座',
         4: '密集·文殊真实名·续部通轨', 5: '阎摩敌·怖畏·护法'}

def toc(n):
    items = [x for x in D if x['vol'] == n]
    count = sum(1 for x in items if x['kind'] != 'h')
    out = ['<details class="dt-toc notranslate" translate="no">',
           f'<summary>第 {n} 卷　<span class="dt-bo" lang="bo">པོད་{FUNC[n-1]}།</span>　{THEME[n]}</summary>', '<ol>']
    i = 0
    for x in items:
        cls = {'h': ' class="h"', 'sub': ' class="sub"'}.get(x['kind'], '')
        num = ''
        if x['kind'] == 'work':
            i += 1
            num = str(i)
        out.append(f'<li{cls}><span class="pg">{num}</span><a href="/{ZH}/read?t={BASE[n]}&amp;pg={x["pg"]}">'
                   f'<span class="t"><span class="dt-bo" lang="bo">{e(SHAD(x["bo"]))}</span>'
                   f'<span class="zh">{e(x["zh"])}</span></span></a></li>')
    out += ['</ol>', '</details>']
    return '\n'.join(out)

p = f'docs/{ZH}/index.md'
s = open(p, encoding='utf-8').read()
pat = re.compile(r'<div class="dt-secgrid.*?</div>|(?:<details class="dt-toc.*?</details>\s*)+', re.S)
s, k = pat.subn(lambda m: '\n\n'.join(toc(n) for n in range(1, 6)) + '\n\n', s, count=1)
assert k == 1
open(p, 'w', encoding='utf-8').write(s)
print(len(D))
