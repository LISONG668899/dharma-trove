#!/usr/bin/env python3
"""由 scripts/sources/jigme-lingpa-toc.json 生成 docs/晋美林巴全集/index.md 的各函篇目。

篇目取自 BDRC 对 W27300（德格版九函，1985 年甘托克影印）的大纲 O4CZ156：篇名由威利转写转为藏文，
起始页即扫描图号，链接用 pg= 跳到该图。第五函大纲中重复录入的一组祈请文已去重。
组标题（如《言说集》《龙钦心髓》）以 li.h 显示，组内细目以 li.sub 显示。
在仓库根目录运行；保留页面原有的简介与“文献来源”。
"""
import html, json, re

ZH = '晋美林巴全集'
D = json.load(open('scripts/sources/jigme-lingpa-toc.json', encoding='utf-8'))
DIG = str.maketrans('0123456789', '༠༡༢༣༤༥༦༧༨༩')
BASE = {n: f'I{4435 + n}' for n in range(1, 10)}
FUNC = ['ཀ', 'ཁ', 'ག', 'ང', 'ཅ', 'ཆ', 'ཇ', 'ཉ', 'ཏ']
e = html.escape
SHAD = lambda t: t if t.endswith(('།', '༔')) else t + '།'
THEME = {1: '《功德藏》根本颂与《二谛车》', 2: '《功德藏》释《遍智车》', 3: '宁玛十万续缘起·问答宝论',
         4: '《密意总集》仪轨释·言说集', 5: '赞颂·仪轨·护法·杂著', 6: '普巴续部法类',
         7: '龙钦心髓（上函）', 8: '龙钦心髓（下函）', 9: '自传·教言与道歌'}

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
s = s.replace('本站收录9卷。', '本站收录9函，依 BDRC 篇目列出各函篇目，藏文篇名照录，中文篇名为本站所译，仅供检索参考，点击即跳到该篇所在扫描页。')
pat = re.compile(r'<div class="dt-secgrid.*?</div>|(?:<details class="dt-toc.*?</details>\n?)+', re.S)
s, k = pat.subn(lambda m: '\n\n'.join(toc(n) for n in range(1, 10)) + '\n', s, count=1)
assert k == 1
open(p, 'w', encoding='utf-8').write(s)
print(len(D))
