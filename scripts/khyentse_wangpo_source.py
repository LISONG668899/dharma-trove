#!/usr/bin/env python3
"""
把 Tsadra Khyentse Lineage Project 网站上的蒋扬钦哲旺波《全集》（宗萨版 2020，25 函）
各篇正文转成本站文集的源文件 scripts/sources/khyentse-wangpo.json.gz。

用法：python3 scripts/khyentse_wangpo_source.py <解压目录（含 index.tsv 与 01…25）>

  · index.tsv 列出全部 1892 个篇目；有正文的 1794 篇各成一个阅读条目
  · 只有 PDF、没有单独正文的 98 条都是“组”（下面另有子篇），在目录里作为小标题
  · 中文篇名取 scripts/sources/khyentse-wangpo-zh.json（键为“函-字母-编号”）
  · 源文本没有分段（句间是两个空格），这里按“༈”与句末断成适合阅读的段
  · 段首标签是篇内段序（源文本不带原书页码）
  · 清理：篇末残留的下一篇起首符“༈”、篇末乱码“�”、个别混入的拉丁字母
"""
import csv, gzip, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET, HARD = 420, 1400


def tid(short):
    """01-KA-002-001 → KW01-KA-002-001（第 23 函字母 'A 去掉撇号）"""
    return 'KW' + short.replace("'", '')


def clean(short, s):
    s = s.replace('﻿', '').replace('\r', '')
    s = s.replace('�', '')
    if short == '20-WA-001-100':
        s = re.sub(r'^\s*v', '', s)
    if short == "23-'A-008":
        s = re.sub(r' ?z ?', ' ', s)
    s = s.rstrip()
    while s.endswith('༈'):
        s = s[:-1].rstrip()
    return s


def split_line(line):
    """一行 → 若干段。“༈”处总是另起；其余断点都在句间的两个空格处：
    散文句末（下一字不是“།”或数字）够长即断；偈颂只在颂号之后断（“…༢  །…”），
    无颂号的长偈颂超过 HARD 才在行首“།”前断。颂号永远留在上一段末尾。"""
    out = []
    for block in re.split(r'\s*(?=༈)', line):
        block = re.sub(r'[ \t]{3,}', '  ', block.strip())
        if not block:
            continue
        start = 0
        for m in re.finditer(r' {1,2}(?=\S)', block):
            n = m.end()
            size = n - start
            if size < TARGET:
                continue
            nxt = block[n]
            before = block[start:m.start()]
            if nxt in '༠༡༢༣༤༥༦༧༨༩':
                continue
            stanza_end = bool(re.search(r'[༠-༩]+$', before))
            if nxt == '།' and not stanza_end and size < HARD:
                continue
            if m.group(0) == ' ' and not stanza_end and size < HARD:
                continue
            out.append(block[start:n].strip())
            start = n
        if block[start:].strip():
            out.append(block[start:].strip())
    return out


def main(root):
    zh = json.load(open(os.path.join(HERE, 'sources', 'khyentse-wangpo-zh.json'), encoding='utf-8'))
    rows = list(csv.DictReader(open(os.path.join(root, 'index.tsv'), encoding='utf-8-sig'), delimiter='\t'))
    ids = [r['篇目编号'].replace('JKW-KABUM-', '') for r in rows]
    has_child = {i for i in ids for j in ids if j != i and j.startswith(i + '-')}
    vols = {}
    for r, short in zip(rows, ids):
        v = int(r['卷'])
        vol = vols.setdefault(v, {'number': v, 'letter': '', 'works': [], 'toc': []})
        level = short.count('-') - 1          # 01-KA-001 → 1；01-KA-001-001 → 2
        title = r['藏文题名'].strip()
        item = {'id': short, 'level': level, 'title': title, 'zh': zh[short],
                'group': short in has_child, 'pdf': r['附属PDF页面'].strip()}
        if r['文件'].strip():
            s = clean(short, open(os.path.join(root, r['文件']), encoding='utf-8').read())
            pieces = [p for line in s.split('\n') for p in split_line(line)]
            paras, carry = [], ''
            for p in pieces:
                if re.fullmatch(r'[༈།\s]+', p):      # 单独的“༈”“།”并入下一段段首
                    carry += p + ' '
                    continue
                p = (carry + p).strip()
                carry = ''
                # 轮图、方阵类作品一行一个音节：连续的短行合为一段
                if len(p) < 30 and paras and len(paras[-1][1]) < 600 and paras[-1][2]:
                    paras[-1][1] += ' ' + p
                    continue
                paras.append(['', p, len(p) < 30])
            if carry.strip() and paras:
                paras[-1][1] += ' ' + carry.strip()
            paras = [b for _, b, _ in paras if re.search(r'[ༀ-࿿]', b)]
            paras = [[str(i), b] for i, b in enumerate(paras, 1)]   # 段首标签用篇内段序（原书无页码）
            t = tid(short)
            item['t'] = t
            vol['works'].append({'order': len(vol['works']) + 1, 't': t, 'title': title,
                                 'zh': zh[short], 'paras': paras})
        vol['toc'].append(item)
    data = {'title': 'འཇམ་དབྱངས་མཁྱེན་བརྩེའི་དབང་པོའི་བཀའ་འབུམ།',
            'source': 'Tsadra Foundation, Khyentse Lineage Project（宗萨版 2020）',
            'volumes': [vols[k] for k in sorted(vols)]}
    out = os.path.join(HERE, 'sources', 'khyentse-wangpo.json.gz')
    raw = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    with gzip.GzipFile(out, 'wb', mtime=0, compresslevel=9) as fh:
        fh.write(raw)
    n = sum(len(v['works']) for v in data['volumes'])
    p = sum(len(w['paras']) for v in data['volumes'] for w in v['works'])
    print(f'{n} 篇，{p} 段，{len(raw) / 1e6:.1f} MB → {os.path.getsize(out) / 1e6:.1f} MB')


if __name__ == '__main__':
    main(sys.argv[1])
