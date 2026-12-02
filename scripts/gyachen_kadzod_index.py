#!/usr/bin/env python3
"""由 scripts/sources/gyachen-kadzod-toc.json 生成 docs/广大教言藏/index.md 的各卷篇目。

篇目取自 BDRC 对 W23723（雪谦版十三卷）的大纲 O01AG03173：篇名由威利转写转为藏文（个别拼写据题名页校正），
起始页即扫描图号，与 OpenPecha I3B3BF097 的页码一致，链接用 pg= 跳到该页。中文篇名为本站所译。
在仓库根目录运行；保留页面原有的简介与“文献来源”。
"""
import html, json, re

ZH = '广大教言藏'
D = json.load(open('scripts/sources/gyachen-kadzod-toc.json', encoding='utf-8'))
M = next(c for c in json.load(open('scripts/collections_sources.json', encoding='utf-8')) if c['key'] == 'gyachen-kadzod')
BASE = {v['number']: v['base'] for v in M['volumes']}
FUNC = ['ཀ', 'ཁ', 'ག', 'ང', 'ཅ', 'ཆ', 'ཇ', 'ཉ', 'ཏ', 'ཐ', 'ད', 'ན', 'པ']
e = html.escape
SHAD = lambda t: t if t.endswith(('།', '༔')) else t + '།'
THEME = {1: '赞颂·上师供·上师瑜伽', 2: '款派真实嘿汝嘎·款派普巴', 3: '摧破·大悲密集·密意总集等灌顶修持',
         4: '时轮·度母·诸佛菩萨供养·焚化仪轨', 5: '引导文·大手印·香巴·他空·问答', 6: '道歌·书信·目录·口授',
         7: '法药·圣地志·题记·装藏·忏罪·煨桑', 8: '护法供养·绘画·文法·医方', 9: '招福·历算·愿文',
         10: '钦哲大传·自传·本藏目录', 11: '极密无上普巴', 12: '大悲密集·上师密意总集', 13: '上师密意总集仪轨'}

def toc(n):
    items = [x for x in D if x['vol'] == n]
    out = ['<details class="dt-toc notranslate" translate="no">',
           f'<summary>第 {n} 卷　<span class="dt-bo" lang="bo">པོད་{FUNC[n-1]}།</span>　{THEME[n]}</summary>', '<ol>']
    for i, x in enumerate(items, 1):
        out.append(f'<li><span class="pg">{i}</span><a href="/{ZH}/read?t={BASE[n]}&amp;pg={x["pg"]}">'
                   f'<span class="t"><span class="dt-bo" lang="bo">{e(SHAD(x["bo"]))}</span>'
                   f'<span class="zh">{e(x["zh"])}</span></span></a></li>')
    out += ['</ol>', '</details>']
    return '\n'.join(out)

p = f'docs/{ZH}/index.md'
s = open(p, encoding='utf-8').read()
pat = re.compile(r'<div class="dt-secgrid.*?</div>\s*|(?:<details class="dt-toc.*?</details>\s*)+', re.S)
s, k = pat.subn(lambda m: '\n\n'.join(toc(n) for n in range(1, 14)) + '\n\n', s, count=1)
assert k == 1
open(p, 'w', encoding='utf-8').write(s)
print(len(D))
