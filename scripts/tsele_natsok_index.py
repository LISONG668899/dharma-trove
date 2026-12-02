#!/usr/bin/env python3
"""由 scripts/sources/tsele-natsok-toc.json 生成 docs/策勒那措让卓全集/index.md 的各卷篇目。

篇目来自 PalriParkhang TEI 录入本（8 卷）：一条 TEI 记录即一篇，题名取篇首，并与各卷卷末目录核对；
卷末目录记录不列。第 8 卷底本只录到原书第 378 页，其后诸篇（如《中阴总义·正念明镜》）未录入。
链接用 rec= 跳到该记录。在仓库根目录运行；保留页面原有的简介与“文献来源”。
"""
import html, json, re

ZH = '策勒那措让卓全集'
D = json.load(open('scripts/sources/tsele-natsok-toc.json', encoding='utf-8'))
DIG = str.maketrans('0123456789', '༠༡༢༣༤༥༦༧༨༩')
e = html.escape
SHAD = lambda t: t if t.endswith(('།', '༔')) else t + '།'
THEME = {1: '自传·道歌·史传·书信', 2: '教诫集·大手印明灯', 3: '祈请文集·答问·了义见修', 4: '愿文集·大手印答问',
         5: '答问·十六尊者仪轨·灌顶', 6: '长寿与本尊灌顶·答问', 7: '发心·修法·朵玛·断法', 8: '伏藏法仪轨'}

def toc(n):
    items = [x for x in D if x['vol'] == n]
    base = f'UT21019-{n:03d}'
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
s = s.replace('本站收录8卷，依电子底本卷次及文献编号阅读；选中文本可在线翻译与收藏。',
              '本站收录8卷，依原卷次列出各卷篇目，藏文篇名照录，中文篇名为本站所译，仅供检索参考，点击即跳到该篇；第8卷电子底本只录到原书第378页，《中阴总义·正念明镜》等其后诸篇尚未收录。选中文本可在线翻译与收藏。')
pat = re.compile(r'<div class="dt-secgrid.*?</div>|(?:<details class="dt-toc.*?</details>\n?)+', re.S)
s, k = pat.subn(lambda m: '\n\n'.join(toc(n) for n in range(1, 9)) + '\n', s, count=1)
assert k == 1
open(p, 'w', encoding='utf-8').write(s)
print(len(D))
