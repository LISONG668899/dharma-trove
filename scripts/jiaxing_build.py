# -*- coding: utf-8 -*-
"""Build the CBETA J collection into the shared Chinese canon reader format."""
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import OrderedDict

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.cache/jiaxing'
DATA = ROOT / 'docs/public/canon/jiaxing'
REV = '8ebac86d00719479db5777dc6cd77ba111c3067a'
REPO = 'https://github.com/cbeta-org/xml-p5.git'
NS = {'t': 'http://www.tei-c.org/ns/1.0'}
XMLID = '{http://www.w3.org/XML/1998/namespace}id'

def git(*args):
    subprocess.run(['git', '-C', str(CACHE), *args], check=True)

def prepare():
    if not (CACHE / '.git').exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        git('init')
        git('remote', 'add', 'origin', REPO)
        git('sparse-checkout', 'init', '--cone')
        git('sparse-checkout', 'set', 'J')
    git('fetch', '--depth=1', '--filter=blob:none', 'origin', REV)
    git('checkout', '--detach', 'FETCH_HEAD')

def local(el):
    return el.tag.rsplit('}', 1)[-1]

def clean(s):
    return re.sub(r'[\r\n\t]+ *', '', s or '').strip(' \u3000')

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

def parse(path):
    root = ET.parse(path).getroot()
    head = root.find('t:teiHeader', NS)
    body = root.find('t:text/t:body', NS)
    if head is None or body is None:
        raise ValueError(f'Missing header/body: {path}')
    chars = {}
    for ch in head.findall('.//t:char', NS):
        mappings = {m.get('type'): m.text for m in ch.findall('t:mapping', NS)}
        comp = next((p.findtext('t:value', '', NS) for p in ch.findall('t:charProp', NS)
                     if p.findtext('t:localName', '', NS) == 'composition'), '')
        code = mappings.get('unicode')
        chars[ch.get(XMLID)] = ''.join(chr(int(n, 16)) for n in re.findall(r'U\+([0-9A-Fa-f]+)', code or '')) or comp or '□'
    skip = {'note', 'mulu', 'anchor', 'lb', 'pb', 'milestone', 'figure', 'graphic', 'space'}
    def inline(e):
        tag = local(e)
        if tag in skip:
            return ''
        if tag == 'g':
            return chars.get(e.get('ref', '').lstrip('#'), e.text or '□')
        if tag in {'app', 'choice'}:
            for wanted in ('lem', 'corr', 'reg', 'orig', 'sic', 'rdg'):
                found = next((c for c in e if local(c) == wanted), None)
                if found is not None:
                    return inline(found)
        if tag == 'lg':
            return '\n'.join(clean(inline(c)) for c in e if local(c) == 'l')
        return (e.text or '') + ''.join(inline(c) + (c.tail or '') for c in e)
    blocks = []
    block_types = {'p':'p', 'head':'h', 'jhead':'j', 'byline':'b', 'lg':'v', 'l':'v',
                   'date':'h', 'label':'h', 'docTitle':'h', 'docAuthor':'b'}
    def emit(kind, text):
        text = '\n'.join(clean(x) for x in text.split('\n')) if kind == 'v' else clean(text)
        if text.strip():
            blocks.append([kind, text])
    def walk(e):
        tag = local(e)
        if tag in skip:
            return
        if tag in block_types:
            emit(block_types[tag], inline(e))
            return
        if tag in {'app','choice','g'}:
            emit('p', inline(e))
            return
        emit('p', e.text or '')
        for c in e:
            walk(c)
            emit('p', c.tail or '')
    walk(body)
    if not blocks:
        raise ValueError(f'No body text: {path}')
    title = next((clean(t.text) for t in head.findall('.//t:titleStmt/t:title', NS)
                  if t.get('level') == 'm' and t.text), path.stem)
    author = clean(head.findtext('.//t:titleStmt/t:author', '', NS))
    extent = clean(head.findtext('.//t:extent', '', NS))
    source = f'https://github.com/cbeta-org/xml-p5/blob/{REV}/J/{path.parent.name}/{path.name}'
    return title, author, extent, blocks, source, ET.tostring(head, encoding='unicode')

def main():
    prepare()
    files = sorted((CACHE / 'J').glob('*/*.xml'))
    if len(files) != 287:
        raise ValueError(f'Unexpected CBETA J file count: {len(files)} (expected 287)')
    works = OrderedDict()
    for path in files:
        m = re.fullmatch(r'J\d+n([AB]\d+\w*)', path.stem)
        if not m:
            raise ValueError(f'Unexpected J work id: {path.stem}')
        key = m[1]
        title, author, extent, blocks, source, header = parse(path)
        w = works.setdefault(key, {'t': key, 'no': int(re.search(r'\d+', key)[0]),
            'title': title, 'juan': extent, 'by': author,
            'sec': '正藏' if key.startswith('A') else '續藏', 'parts': [], 'toc': 0})
        chunks = []
        current, size = [], 0
        for block in blocks:
            if size >= 150000 and current:
                chunks.append(current)
                current, size = [], 0
            current.append(block)
            size += len(block[1])
        if current:
            chunks.append(current)
        for i, chunk in enumerate(chunks, 1):
            w['parts'].append(path.parent.name + (f' · {i}/{len(chunks)}' if len(chunks) > 1 else ''))
            write(DATA / key / f"{len(w['parts'])}.json", {'t': key, 'p': len(w['parts']),
                 'blocks': chunk, 'source': source, 'header': header})
    catalog = sorted(works.values(), key=lambda w: w['t'])
    if len(catalog) != 285:
        raise ValueError(f'Unexpected CBETA J work count: {len(catalog)} (expected 285)')
    write(DATA / 'catalog.json', catalog)
    print(f'CBETA Jiaxing {REV}: {len(files)} XML files, {len(catalog)} works')

if __name__ == '__main__':
    main()
