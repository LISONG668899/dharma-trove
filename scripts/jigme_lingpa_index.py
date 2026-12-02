#!/usr/bin/env python3
"""由 scripts/sources/jigme-lingpa-toc.json 生成 docs/晋美林巴全集/index.md 的各函篇目。

正文为互校本：以阿宗寺版十四函（BDRC W7477，帕罗重印）OCR 为底本，德格版九函（W27300）OCR 参校。
篇目取自 BDRC 对 W7477 的大纲 O00PD104967：篇名由威利转写转为藏文，起始页即扫描图号，链接用 pg= 跳到该图。
《龙钦虚空瑜伽士零散著作汇编》《赞颂二十五篇》两组的细目依德格版大纲 O4CZ156 补入，起始页按两版对齐推定。
组标题（如《言说集》《龙钦心髓》）以 li.h 显示，组内细目以 li.sub 显示。
在仓库根目录运行；保留页面原有的简介与“文献来源”。
"""
import html, json, re

ZH = '晋美林巴全集'
D = json.load(open('scripts/sources/jigme-lingpa-toc.json', encoding='utf-8'))
DIG = str.maketrans('0123456789', '༠༡༢༣༤༥༦༧༨༩')
BASE = {n: f'I{658 + n:04d}' for n in range(1, 15)}
FUNC = ['ཀ', 'ཁ', 'ག', 'ང', 'ཅ', 'ཆ', 'ཇ', 'ཉ', 'ཏ', 'ཐ', 'ད', 'ན', 'པ', 'ཨ']
e = html.escape
SHAD = lambda t: t if t.endswith(('།', '༔')) else t + '།'
THEME = {1: '《功德藏》根本颂·《二谛车》（一）', 2: '《二谛车》（二）', 3: '《二谛车》（三）',
         4: '《二谛车》末册·龙钦虚空瑜伽士零散著作', 5: '《密意总集》仪轨释·愿文释·赞颂',
         6: '问答宝论·书信·辨旧译', 7: '言说集', 8: '修法·事业·注疏·护法', 9: '普巴续部法类',
         10: '龙钦心髓（上函）', 11: '龙钦心髓（下函）', 12: '龙钦心髓圆满次第·引导·前行',
         13: '宁玛十万续缘起', 14: '闻法录·传记'}

def toc(n):
    items = [x for x in D if x['vol'] == n]
    count = sum(1 for x in items if x['kind'] != 'h')
    out = ['<details class="dt-toc notranslate" translate="no">',
           f'<summary>第 {n} 函　<span class="dt-bo" lang="bo">པོད་{FUNC[n-1]}།</span>　{THEME[n]}</summary>', '<ol>']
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
s, k = pat.subn(lambda m: '\n\n'.join(toc(n) for n in range(1, 15)) + '\n\n', s, count=1)
assert k == 1
open(p, 'w', encoding='utf-8').write(s)
print(len(D))
