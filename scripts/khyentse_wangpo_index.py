#!/usr/bin/env python3
"""由 scripts/sources/khyentse-wangpo.json.gz 生成 docs/蒋扬钦哲旺波全集/index.md（简介、分组与各函篇目）。在仓库根目录运行。"""
import gzip, json, html, sys
ZH = '蒋扬钦哲旺波全集'
BO = 'འཇམ་དབྱངས་མཁྱེན་བརྩེའི་དབང་པོའི་བཀའ་འབུམ།'
LET = 'ཀ ཁ ག ང ཅ ཆ ཇ ཉ ཏ ཐ ད ན པ ཕ བ མ ཙ ཚ ཛ ཝ ཞ ཟ འ ཡ ར'.split()
d = json.loads(gzip.decompress(open('scripts/sources/khyentse-wangpo.json.gz', 'rb').read()))
V = {v['number']: v for v in d['volumes']}
e = html.escape

def toc(n):
    v = V[n]
    out = [f'<details class="dt-toc notranslate" translate="no">',
           f'<summary>第 {n} 函　<span class="dt-bo" lang="bo">{LET[n-1]}</span>　{len(v["works"])} 篇</summary>', '<ol>']
    for it in v['toc']:
        num = it['id'].split('-', 2)[2]
        lvl = it['level']
        cls = 'h' if it['group'] and lvl == 1 else ('' if lvl == 1 else ('sub' if lvl == 2 else 'sub2'))
        pg = num.split('-')[-1].lstrip('0') or '0'
        t = f'<span class="t"><span class="dt-bo" lang="bo">{e(it["title"])}</span><span class="zh">{e(it["zh"])}</span></span>'
        body = f'<a href="/{ZH}/read?t={it["t"]}">{t}</a>' if it.get('t') else t
        c = f' class="{cls}"' if cls else ''
        out.append(f'<li{c}><span class="pg">{pg}</span>{body}</li>')
    out += ['</ol>', '</details>', '']
    return '\n'.join(out)

SECTIONS = [
  ('赞颂、祈请与言论', [1, 2], '第1函收诸佛菩萨与历代祖师赞颂、为诸上师所作的祈请与长寿颂；第2函收大师的言论集——赞颂诸圣地与静处、劝学、辨析诸乘与宗义的短论，以及他人为大师所作的祈请与传略。'),
  ('笔记、问答与显密论述', [3, 4, 5, 6], '第3—4函是大师读经听法时所记的笔记与教证摘录，涉及幻化网、律仪、中观、对法、密集、胜乐、断法等；第5—6函收简要问答、《明辨诸乘》、密集与时轮摘要、《修次中篇》科判、四谛缘起、四宗二谛、萨迦派见地与他空中观的论述。'),
  ('新译诸派修法', [7, 8, 9, 10, 11], '胜乐耳传与那若空行、大手印心性休息与观音诸派赤裸引导、无量寿与白度母等长寿法、文殊妙音诸法、度母诸派、修心与噶当引导、波东派大手印与断法、不动佛与尊者供养、作明佛母等怀摄诸法，多为大师整理诸派传承所写的成就法、随许与引导文。'),
  ('旧译与伏藏修法', [12, 13, 14, 15, 16], '毗玛心髓前行、八大法行、金刚萨埵意修、无量寿摄精华、寂忿密意自解脱、意修遣除一切障、三根本善逝总集、耳传真实意与普巴、龙钦心髓诸修法，以及大量传承祈请；第16函末附文书范本与《诗镜》例诗。'),
  ('明处：辞藻、医方与造像', [17], '必需同义词汇、内外明处与工巧明短论、医方明诸篇（风病、白脉病、珍宝丸、黑药炼制等方剂与经验录），以及唐卡布局说明。'),
  ('书信、教法史与传记', [18, 19, 20], '书信范例、显密教法源流与新旧密咒座次、来藏译师班智达名录与诸师传记零篇，以及大师致各方上师、法王与政府的献礼文书和零散书信。'),
  ('仪轨杂篇', [21], '通用会供、酬补、煨桑、地神与护法供养，造塔、装藏、轮图与伏藏瓶的实修，以及延寿赎命、守护回遮、丸药等日常所需仪轨。'),
  ('上师瑜伽、金刚道歌与教言', [22, 23], '第22函收护法供养、新伏藏誓物目录、诸种上师瑜伽，以及一百余首金刚即兴歌；第23函收道歌补遗、大圆满五自解脱、教诫禅修者的道次第、诸寺规章与得法录。'),
  ('目录与传记', [24, 25], '第24函收诸大文集与修法总集的目录、卫藏圣地所依目录、回向吉祥颂与若干补遗；第25函是大师略传与刻版题记。'),
]

head = f'''---
title: {ZH}
aside: false
sidebar: false
---

# {ZH}

<p class="dt-bo-title notranslate" lang="bo" translate="no">{BO}</p>

蒋扬钦哲旺波（1820—1892），伏藏名白玛沃色多昂林巴，生于康区德格地隆谷的底果村，十二岁时被认定为俄尔寺塔孜堪钦强巴南喀奇美的转世，亦被视为晋美林巴的化身，后以萨迦派宗萨寺为主要驻锡地。大师一生依止一百五十余位上师，领受约七百函经论的诵传，兼承旧译与新译诸派教法，并持“七种教授传承”，被视为莲师授记的五大伏藏王中的最后一位。他与蒋贡康楚、秋吉林巴同为利美（不分教派）运动的开创者，广搜行将断绝的修行传承，或亲自编写成就法、灌顶仪轨与引导文，或交由康楚收入《五大宝藏》，对后世各派影响极深。

本站收录宗萨版《全集》（2020）25函，正文取自 Tsadra 基金会 Khyentse Lineage Project 的录入本。全书目录共1892条，有正文的1794篇各为一个阅读条目；其余98条是组题，下面另有子篇，在目录中作为小标题列出。源文本不带原书页码，段首数字是篇内段序。藏文篇名依原书，中文篇名为本站所译，仅供检索参考。选中文本可在线翻译与收藏。
'''
parts = [head]
for title, vols, desc in SECTIONS:
    parts.append(f'## {title}\n\n{desc}\n')
    for n in vols:
        parts.append(toc(n))
parts.append('## 来源\n\n正文：[Khyentse Lineage Project](https://khyentselineage.tsadra.org/index.php/Main_Page)（© Tsadra Foundation），宗萨版《全集》（2020）录入本。本站只按段落重排、去掉个别混入的杂字，文字未作校勘。\n')
open(f'docs/{ZH}/index.md', 'w').write('\n'.join(parts))
print(sum(len(V[n]['toc']) for n in V))
