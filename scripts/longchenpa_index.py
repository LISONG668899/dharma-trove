#!/usr/bin/env python3
"""由 scripts/sources/longchenpa-toc.json 生成 docs/龙钦巴大师全集/index.md 的各卷篇目。

篇目来自 KarmaDelek TEI 录入本（2009 年北京版 26 卷）：一条 TEI 记录即一篇，题名取各篇开头；
每卷卷末重复的大师略传、出版说明、前言、编辑说明与本卷目录不列。链接用 rec= 跳到该记录。
在仓库根目录运行；保留页面原有的简介、分组与“文献来源”。
"""
import html, json, re

ZH = '龙钦巴大师全集'
D = json.load(open('scripts/sources/longchenpa-toc.json', encoding='utf-8'))
DIG = str.maketrans('0123456789', '༠༡༢༣༤༥༦༧༨༩')
e = html.escape
SHAD = lambda t: t if t.endswith(('།', '༔')) else t + '།'
GROUPS = {'四部心髓': range(1, 13), '七宝藏': range(13, 20), '三休息与三自解脱': range(20, 23),
          '秘密藏续及注疏': range(23, 24), '杂著': range(24, 27)}

def toc(n):
    items = [x for x in D if x['vol'] == n]
    base = f'UT1KG4884-{n:03d}'
    out = ['<details class="dt-toc notranslate" translate="no">',
           f'<summary>第 {n} 卷　<span class="dt-bo" lang="bo">པོད་{str(n).translate(DIG)}།</span>　{len(items)} 篇</summary>', '<ol>']
    for i, x in enumerate(items, 1):
        cls = ' class="sub"' if x['kind'] == 'note' else ''
        out.append(f'<li{cls}><span class="pg">{i}</span><a href="/{ZH}/read?t={base}&amp;rec={x["rec"]}">'
                   f'<span class="t"><span class="dt-bo" lang="bo">{e(SHAD(x["bo"]))}</span>'
                   f'<span class="zh">{e(x["zh"])}</span></span></a></li>')
    out += ['</ol>', '</details>']
    return '\n'.join(out)

p = f'docs/{ZH}/index.md'
s = open(p, encoding='utf-8').read()
s = s.replace('依四部心髓、七宝藏、三休息与三自解脱、《秘密藏续》及注疏、杂著分类阅读，保留原卷次及文献编号；',
              '依四部心髓、七宝藏、三休息与三自解脱、《秘密藏续》及注疏、杂著分类，各卷列出篇目，藏文篇名照录，中文篇名为本站所译，仅供检索参考，点击即跳到该篇；')
for title, vols in GROUPS.items():
    pat = re.compile(r'(## ' + re.escape(title) + r'\n\n)(?:<div class="dt-secgrid.*?</div>|(?:<details class="dt-toc.*?</details>\n?)+)', re.S)
    s, k = pat.subn(lambda m: m.group(1) + '\n\n'.join(toc(n) for n in vols), s)
    assert k == 1, title
open(p, 'w', encoding='utf-8').write(s)
print(len(D))
