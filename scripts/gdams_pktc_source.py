#!/usr/bin/env python3
"""
把白莲花网站（norbu-treasury）里 PKTC 人工录入本《གདམས་ངག་མཛོད།》的各篇 .md
转成本站文集的源文件 scripts/sources/dam-ngag-dzod-pktc.json.gz。

用法：python3 scripts/gdams_pktc_source.py <norbu-treasury 目录> <中文篇名 JSON>

  · 一篇一个阅读条目；篇名取各篇 frontmatter 的 title，中文篇名另由 JSON（键为“函.篇”，如 "3.14"）提供
  · <p class="bo"> 为一段；<h1>（题名页）、作者行各成一段
  · 小字注释 <span class="yig-chung">…</span> 用 … 包住，阅读页显示为小号字，检索时去掉
  · <span class="rz-pg">༢</span> 是原书页码：段首标签取该段开头所在的页
"""
import glob, gzip, html, json, os, re, sys

VOLS = 'ka kha ga nga ca cha ja nya ta tha da na pa pha ba ma tsa tsha'.split()
LETTERS = 'ཀ ཁ ག ང ཅ ཆ ཇ ཉ ཏ ཐ ད ན པ ཕ བ མ ཙ ཚ'.split()
SMALL_OPEN, SMALL_CLOSE = '', ''


def text_of(fragment, page):
    """一段 HTML → (纯文本, 段首页码, 段末页码)"""
    first = None
    out = []
    pos = 0
    for m in re.finditer(r'<span class="rz-pg">([^<]*)</span>|<span class="yig-chung">|</span>|<[^>]+>', fragment):
        out.append(fragment[pos:m.start()])
        pos = m.end()
        tag = m.group(0)
        if m.group(1) is not None:
            pg = m.group(1).strip()
            if pg:
                if first is None and not ''.join(out).strip():
                    first = pg
                page = pg
        elif tag == '<span class="yig-chung">':
            out.append(SMALL_OPEN)
        elif tag == '</span>':
            out.append(SMALL_CLOSE)
    out.append(fragment[pos:])
    s = html.unescape(''.join(out))
    s = re.sub(r'\s+', ' ', s).strip()
    s = s.replace(SMALL_OPEN + SMALL_CLOSE, '')
    return s, first, page


def work(path):
    raw = open(path, encoding='utf-8').read()
    _, fm, body = raw.split('---', 2)
    title = re.search(r'(?m)^title:\s*(.*)$', fm).group(1).strip()
    order = int(re.search(r'(?m)^order:\s*(\d+)', fm).group(1))
    paras, page = [], ''
    for m in re.finditer(r'<(h1|p)([^>]*)>(.*?)</\1>', body, re.S):
        tag, attrs, inner = m.groups()
        if 'rz-src' in attrs:
            continue
        txt, first, page_after = text_of(inner, page)
        start = first or page
        page = page_after
        if not re.search(r'[ༀ-࿿]', txt):
            continue
        if 'rz-note-cut' in attrs:
            txt = '（录入本至此止，原书下文未录入）'
        paras.append([start, txt])
    return order, title, paras


def main(root, zh_path):
    zh = json.load(open(zh_path, encoding='utf-8'))
    vols = []
    for vi, v in enumerate(VOLS, 1):
        works = []
        for f in sorted(glob.glob(os.path.join(root, 'texts/dpe-tshogs/gdams-ngag-mdzod', v, '*.md'))):
            order, title, paras = work(f)
            key = f'{vi}.{order:02d}'
            works.append({'order': order, 'title': title,
                          'zh': '本卷目录' if order == 0 else zh[key], 'paras': paras})
        vols.append({'number': vi, 'letter': LETTERS[vi - 1], 'works': works})
    data = {'title': 'གདམས་ངག་མཛོད།', 'source': 'PKTC (Padma Karpo Translation Committee) 人工录入本',
            'volumes': vols}
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sources', 'dam-ngag-dzod-pktc.json.gz')
    raw = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    with gzip.GzipFile(out, 'wb', mtime=0, compresslevel=9) as fh:
        fh.write(raw)
    n = sum(len(v['works']) for v in vols)
    print(f'{n} 篇，{len(raw) / 1e6:.1f} MB → {os.path.getsize(out) / 1e6:.1f} MB')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
