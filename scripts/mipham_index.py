#!/usr/bin/env python3
"""由 scripts/sources/mipham-toc.json 生成 docs/麦彭仁波切全集/index.md。

篇目取自 2019 年四川民族出版社 32 卷本（BDRC W3CN27471）各卷卷首的目录，
页码换算成扫描图号（与阅读页段首页码一致），链接用 pg= 跳到该页。
后几卷目录把一组短篇写在同一个页码下，这里列作该篇之下的子目，不单独链接。
在仓库根目录运行。
"""
import html, json

ZH = '麦彭仁波切全集'
D = json.load(open('scripts/sources/mipham-toc.json', encoding='utf-8'))
V = {v['volume']: v for v in D}
DIG = str.maketrans('0123456789', '༠༡༢༣༤༥༦༧༨༩')
e = html.escape
SHAD = lambda t: t if t.endswith(('།', '༔', '༴')) else t + '།'

def toc(n):
    v = V[n]
    count = len(v['items']) + sum(len(i['subs']) for i in v['items'])
    out = ['<details class="dt-toc notranslate" translate="no">',
           f'<summary>第 {n} 卷　<span class="dt-bo" lang="bo">པོད་{str(n).translate(DIG)}།</span>　{count} 篇</summary>', '<ol>',
           f'<li class="h"><span class="pg"></span><a href="/{ZH}/read?t={v["base"]}&amp;p=1"><span class="t"><span class="zh">从卷首读起</span></span></a></li>']
    for it in v['items']:
        t = f'<span class="t"><span class="dt-bo" lang="bo">{e(SHAD(it["bo"]))}</span><span class="zh">{e(it["zh"])}</span></span>'
        if it['img']:
            out.append(f'<li><span class="pg">{it["img"]}</span><a href="/{ZH}/read?t={v["base"]}&amp;pg={it["img"]}">{t}</a></li>')
        else:
            out.append(f'<li><span class="pg"></span>{t}</li>')
        for s in it['subs']:
            out.append(f'<li class="sub"><span class="pg"></span><span class="t"><span class="dt-bo" lang="bo">{e(SHAD(s["bo"]))}</span><span class="zh">{e(s["zh"])}</span></span></li>')
    out += ['</ol>', '</details>', '']
    return '\n'.join(out)

SECTIONS = [
  ('吉祥颂、历算、诗学与工巧医方', [1, 2, 3], '第1卷以《吉祥八颂》及其释义开篇，收歌舞、羌姆、欲论，以及星算、时轮历算、五行算诸篇；第2卷收妙音占卜、《吉祥战胜续》释、《诗镜》释、难作体赞颂与书信格式；第3卷是造像度量等工巧明著作，以及《医方四续》难点注、宇妥卷轴口诀与方剂。'),
  ('声明与量论', [4, 5, 6], '声明《妙音语镜》与藏梵对照；《量理宝藏论》《集量论》注释；《释量论》明释《善说光明藏》。'),
  ('言论、仪轨与目录', [7, 8, 9], '《王道论》与零散言论、教诫；《能仁仪轨·加持宝藏》；《七宝藏》、绒宗、巴珠诸全集目录，以及麦彭仁波切略传与著作目录。'),
  ('显宗论释', [10, 11, 12, 13, 14, 15, 16], '依三转法轮次第排列：随念三宝、极乐愿、律仪诸注；《俱舍》《集论》；缘起、唯识、《摄大乘》与《中论》注；《入中论》《中观庄严论》释；《般若摄颂》《现观庄严论》注；《宝性论》注、如来藏大疏《狮子吼》与《辨法法性》《辨中边》释；《经庄严论》释。'),
  ('智者入门、定解宝灯与答辩', [17, 18], '《智者入门》及其科判、摄颂，五宝剑论、五青莲，《定解宝灯论》《三律仪一体》，龙钦巴《如意宝藏论》科判与难释；章嘉《见地道歌》释、《入行论·智慧品》释及与洛桑饶赛等人的往复答辩。'),
  ('新译密续释', [19, 20, 21, 22], '事续修咒要略、《禅定后续》释、萨惹哈《道歌藏》注、密集五次第与六加行笔记；时轮圆满次第要点，以及时轮续释《金刚日光》五品。'),
  ('旧译密续与大圆满', [23, 24], '辨基道果、《口诀见鬘》注、《秘密藏续》总义《光明藏》、《真实意成就》释、八大法行总义；本然心光明诸论、观心口诀、《咕如七句祈请》释与文殊大圆满发愿。'),
  ('修法与仪轨', [25, 26, 27], '诸佛菩萨名号、陀罗尼与《八近侍子修法·珍宝藏瓶》所收数十种短修法；觉囊时轮、八大法行、续派文殊诸修法；长寿主、黑心橛、阎魔敌、马头明王、普巴等猛修法类。'),
  ('护法、事业与占卜', [28, 29, 30], '格萨尔诸修法与护法供赞汇编、地仪轨与开光、火供，《种种事业咒囊》所收息增怀诛诸小事业；《所需宝藏贤瓶》、吸治法、镜占与箭占；骰绳占。'),
  ('煨桑、朵法与赞颂祈请', [31, 32], '四宾客供、诸种桑供与风马、调治显有之大朵、线十字与赎魂；末卷收赞颂、祈请文汇编《佛子欢喜之乐》。'),
]

head = f'''---
title: {ZH}
aside: false
sidebar: false
---

# {ZH}

<p class="dt-bo-title notranslate" lang="bo" translate="no">མི་ཕམ་རིན་པོ་ཆེའི་གསུང་འབུམ།</p>

麦彭仁波切（1846—1912），蒋扬钦哲旺波、巴珠仁波切的弟子，近代宁玛派最重要的上师之一，藏地尊为文殊菩萨的化现、“一切智者”。他以宁玛派的见地重新阐释显密教理，著述遍及中观、因明、如来藏、大圆满、密续释论，以及声明、医方、工巧、历算等五明之学。

本站收录2019年四川民族出版社32卷本（噶陀寺编订）。各卷篇目依原书卷首目录，藏文篇名照录，中文篇名为本站所译，仅供检索参考；后几卷目录在同一页码下连列多篇短作，列为子目。篇目前的数字是扫描图号，与阅读页段首页码一致，点击即跳到该页。正文为 OCR 转录本，尚待校勘。选中文本可在线翻译与收藏。
'''
parts = [head]
for title, vols, desc in SECTIONS:
    parts.append(f'## {title}\n\n{desc}\n')
    for n in vols:
        parts.append(toc(n))
src = open(f'docs/{ZH}/index.md', encoding='utf-8').read()
tail = src[src.index('<details class="dt-collection-source">'):]
parts.append(tail.rstrip() + '\n')
open(f'docs/{ZH}/index.md', 'w', encoding='utf-8').write('\n'.join(parts))
print(sum(len(V[n]['items']) for n in V))
