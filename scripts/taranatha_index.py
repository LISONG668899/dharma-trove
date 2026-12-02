#!/usr/bin/env python3
"""由 scripts/sources/taranatha-toc.json 生成 docs/多罗那他全集/index.md 的各卷篇目。

篇目来自 KarmaDelek TEI 录入本（2008 年北京校勘本 45 卷）：以 ༄༅ 起首的一条 TEI 记录即一篇，
题名取篇首（与页脚书名、各卷卷首目录核对）；各卷扉页、卷首目录及一篇中途分出的续记录不列。
第 11、12 卷录入本用旧式藏文字体编码，篇名据该卷卷首目录补出。链接用 rec= 跳到该记录。
在仓库根目录运行；保留页面原有的简介与“文献来源”。
"""
import html, json, re

ZH = '多罗那他全集'
D = json.load(open('scripts/sources/taranatha-toc.json', encoding='utf-8'))
DIG = str.maketrans('0123456789', '༠༡༢༣༤༥༦༧༨༩')
e = html.escape
SHAD = lambda t: t if t.endswith(('།', '༔')) else t + '།'
THEME = {1: '自传（上）', 2: '自传（下）·秘密传·道歌', 3: '道歌·灌顶略说释·时轮源流', 4: '时轮灌顶与修法',
         5: '时轮仪轨·坛城仪轨广释', 6: '时轮生起次第广释', 7: '六支瑜伽引导', 8: '六支瑜伽', 9: '密集',
         10: '五次第大疏', 11: '阎魔敌·大威德', 12: '阎魔敌·大威德', 13: '胜乐', 14: '胜乐',
         15: '胜乐黑行派修法广释', 16: '胜乐论释与引导', 17: '胜乐大赞及自释（上）', 18: '胜乐大赞自释（下）',
         19: '道歌释·密续释', 20: '密法杂集·金刚四座', 21: '喜金刚', 22: '大幻化·佛顶骷髅',
         23: '金刚瑜伽母·度母瑜伽母', 24: '度母·尼古六法·五部续', 25: '不动·金刚手·金刚童子·马头·普明',
         26: '事部·长寿·不动佛', 27: '瑜伽王·白度母', 28: '六臂怙主·四面怙主', 29: '本尊海修法', 30: '本尊海修法（续）',
         31: '六臂怙主·百八修法', 32: '佛陀本生事业', 33: '印度佛教史·七系付法传', 34: '经释·传记·圣地志·香巴源流',
         35: '经论与愿文释', 36: '他空中观·道次第·修心', 37: '声明', 38: '杂著·传记', 39: '香巴法类·断法',
         40: '续部总建立·喜金刚', 41: '五部续·大威德', 42: '护法·《亲友书》释', 43: '中观决定释笔记',
         44: '娘地史话', 45: '杂著'}

def toc(n):
    items = [x for x in D if x['vol'] == n]
    base = f'UT1PD45495-{n:03d}'
    out = ['<details class="dt-toc notranslate" translate="no">',
           f'<summary>第 {n} 卷　<span class="dt-bo" lang="bo">པོད་{str(n).translate(DIG)}།</span>　{THEME[n]}</summary>', '<ol>']
    for i, x in enumerate(items, 1):
        zh = x['zh'] if x['kind'] != 'cont' or x['zh'].endswith('（续）') else x['zh'] + '（续）'
        out.append(f'<li><span class="pg">{i}</span><a href="/{ZH}/read?t={base}&amp;rec={x["rec"]}">'
                   f'<span class="t"><span class="dt-bo" lang="bo">{e(SHAD(x["bo"]))}</span>'
                   f'<span class="zh">{e(zh)}</span></span></a></li>')
    out += ['</ol>', '</details>']
    return '\n'.join(out)

p = f'docs/{ZH}/index.md'
s = open(p, encoding='utf-8').read()
s = s.replace('本站收录2008年北京校勘本45卷，依原卷次阅读；选中文本可在线翻译与收藏。',
              '本站收录2008年北京校勘本45卷，依原卷次列出各卷篇目，藏文篇名照录，中文篇名为本站所译，仅供检索参考，点击即跳到该篇；选中文本可在线翻译与收藏。')
pat = re.compile(r'<div class="dt-secgrid.*?</div>|(?:<details class="dt-toc.*?</details>\n?)+', re.S)
s, k = pat.subn(lambda m: '\n\n'.join(toc(n) for n in range(1, 46)) + '\n', s, count=1)
assert k == 1
open(p, 'w', encoding='utf-8').write(s)
print(len(D))
