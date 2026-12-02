#!/usr/bin/env python3
"""由 scripts/sources/khenpo-ngakchung-toc.json 生成 docs/堪布阿琼全集/index.md 的各卷篇目。

篇目来自 Palri Parkhang TEI 录入本（BDRC W22946）：一条 TEI 记录即一篇，题名取各篇开头的“……བཞུགས་སོ”，
无题名者录首句；各卷目录记录不列。中文篇名为本站所译。链接用 rec= 跳到该记录。
在仓库根目录运行；保留页面原有的简介与“文献来源”。
"""
import html, json, re

ZH = '堪布阿琼全集'
D = json.load(open('scripts/sources/khenpo-ngakchung-toc.json', encoding='utf-8'))
DIG = str.maketrans('0123456789', '༠༡༢༣༤༥༦༧༨༩')
e = html.escape
def SHAD(t):
    if t.endswith(('།', '༔', 'ཿ')): return t
    return t + ('་།' if t.endswith('ང') else '།')
THEME = {1: '自传·祈请·寺规·仪轨·教言', 2: '修持仪轨·教言·书信', 3: '上师修法·文殊·空行·度母',
         4: '威猛金刚·黑马头明王', 5: '普巴·上师供·护法', 6: '《中观四百论》释', 7: '《入中论》释·中观要义',
         8: '中观·因明·密集·三律仪等杂著', 9: '立断顿超笔记·《智慧上师》总义', 10: '《智慧上师》总义·闭关实修'}

def toc(n):
    items = [x for x in D if x['vol'] == n]
    base = f'UT22946-{n:03d}'
    out = ['<details class="dt-toc notranslate" translate="no">',
           f'<summary>第 {n} 卷　<span class="dt-bo" lang="bo">པོད་{str(n).translate(DIG)}།</span>　{THEME[n]}</summary>', '<ol>']
    for i, x in enumerate(items, 1):
        out.append(f'<li><span class="pg">{i}</span><a href="/{ZH}/read?t={base}&amp;rec={x["rec"]}">'
                   f'<span class="t"><span class="dt-bo" lang="bo">{e(SHAD(x["bo"]))}</span>'
                   f'<span class="zh">{e(x["zh"])}</span></span></a></li>')
    out += ['</ol>', '</details>']
    return '\n'.join(out)

p = f'docs/{ZH}/index.md'
s = open(p, encoding='utf-8').read()
s = s.replace('本站收录10卷，依电子底本卷次及文献编号阅读；',
              '本站收录10卷，各卷列出篇目，共 228 篇，藏文为底本题名（无题名者录首句），中文篇名为本站所译，仅供检索参考，点击即跳到该篇；')
pat = re.compile(r'<div class="dt-secgrid.*?</div>\s*|(?:<details class="dt-toc.*?</details>\s*)+', re.S)
s, k = pat.subn(lambda m: '\n\n'.join(toc(n) for n in range(1, 11)) + '\n\n', s, count=1)
assert k == 1
open(p, 'w', encoding='utf-8').write(s)
print(len(D))
