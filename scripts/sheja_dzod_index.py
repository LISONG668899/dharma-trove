#!/usr/bin/env python3
"""由 scripts/sources/sheja-dzod-toc.json 生成 docs/所知藏/index.md 的篇目。

底本为 DharmaDownload 的 UT5488（BDRC W5488）十条记录：第一条是根本颂《遍知所知》十品与提要《所知明示》，
其余九条依次是自释《所知无边海》第二至第十品。第一品自释不在此本中，另据 Rangjung Yeshe Wiki 威利转写补入（UT5488-RY-0001，缺第三章，该章链到根本颂）。各品下列四章，
章名取自自释每章末尾的结题语，链接用 pg= 跳到该章开头所在的段号。在仓库根目录运行。
"""
import html, json, re

ZH = '所知藏'
D = json.load(open('scripts/sources/sheja-dzod-toc.json', encoding='utf-8'))
e = html.escape
SHAD = lambda t: t if t.endswith(('།', '༔')) else t + '།'

def block(sec):
    out = ['<details class="dt-toc notranslate" translate="no">',
           f'<summary>{e(sec["label"])}　<span class="dt-bo" lang="bo">{e(sec["bo"])}</span>　{e(sec["zh"])}</summary>', '<ol>']
    for i, x in enumerate(sec['items'], 1):
        out.append(f'<li><span class="pg">{i}</span><a href="{e(x["href"]) if x.get("href") else f'/{ZH}/read?t={sec["t"]}&amp;pg={x["pg"]}'}">'
                   f'<span class="t"><span class="dt-bo" lang="bo">{e(SHAD(x["bo"]))}</span>'
                   f'<span class="zh">{e(x["zh"])}</span></span></a></li>')
    out += ['</ol>', '</details>']
    return '\n'.join(out)

p = f'docs/{ZH}/index.md'
s = open(p, encoding='utf-8').read()
pat = re.compile(r'<div class="dt-secgrid.*?</div>\s*|(?:<details class="dt-toc.*?</details>\s*)+', re.S)
s, k = pat.subn(lambda m: '\n\n'.join(block(x) for x in D) + '\n\n', s, count=1)
assert k == 1
open(p, 'w', encoding='utf-8').write(s)
print(len(D), sum(len(x['items']) for x in D))
