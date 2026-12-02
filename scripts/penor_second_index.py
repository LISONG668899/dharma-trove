#!/usr/bin/env python3
"""由 scripts/sources/penor-second-toc.json 生成 docs/第二世贝诺法王全集/index.md 的各卷篇目。

篇目来自 Palri Parkhang TEI 录入本（BDRC W21825）：一条 TEI 记录即一篇，题名取各篇开头的“……བཞུགས་སོ”，
无题名者录首句；各卷目录记录及缺文记录不列。中文篇名为本站所译。链接用 rec= 跳到该记录。
在仓库根目录运行；保留页面原有的简介与“文献来源”。
"""
import html, json, re

ZH = '第二世贝诺法王全集'
D = json.load(open('scripts/sources/penor-second-toc.json', encoding='utf-8'))
DIG = str.maketrans('0123456789', '༠༡༢༣༤༥༦༧༨༩')
e = html.escape
def SHAD(t):
    if t.endswith(('།', '༔', 'ཿ')): return t
    return t + ('་།' if t.endswith('ང') else '།')
THEME = {1: '传记·赞颂·论释·律仪', 2: '修法仪轨·灌顶次第·天法', 3: '威猛金刚·猛厉上师·护法',
         4: '大修念诵编排·朵玛回遮·法会规程', 5: '上师瑜伽·祈请·教言·前行', 6: '僧规·天法仪轨·大圆满引导'}

def toc(n):
    items = [x for x in D if x['vol'] == n]
    base = f'UT21825-{n:03d}'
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
s = s.replace('本站收录6卷，依电子底本卷次及文献编号阅读；',
              '本站收录6卷，各卷列出篇目，共 269 篇，藏文为底本题名（无题名者录首句），中文篇名为本站所译，仅供检索参考，点击即跳到该篇；')
pat = re.compile(r'<div class="dt-secgrid.*?</div>\s*|(?:<details class="dt-toc.*?</details>\s*)+', re.S)
s, k = pat.subn(lambda m: '\n\n'.join(toc(n) for n in range(1, 7)) + '\n\n', s, count=1)
assert k == 1
open(p, 'w', encoding='utf-8').write(s)
print(len(D))
