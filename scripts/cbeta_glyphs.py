"""Pinned CBETA font, external character data, and original glyph images."""
import hashlib
import json
import re
import struct
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.cache/cbeta-glyphs'
PUBLIC = ROOT / 'docs/public'
FONT_REV = '5360117ea87a6eb74ec6aa33b16b4c227bb53b2e'
MAP_REV = '857156a6d9f37a020d34099447b51a0b72264620'
IMAGES = {
    'CB': ('gaiji-CB', 'e402e97cf0065bd3f13854c0b1c92efe23f859c1'),
    'SD': ('sd-gif', '45afba18e236d00b6374ab609b4690473ebe33b9'),
    'RJ': ('rj-gif', 'f68a8b9c5520bb3f6892af5d0d009d23dfb94a1e'),
}
ID_RE = re.compile(r'^(?:CB\d{5,6}|(?:SD|RJ)-[0-9A-F]{4})$')
GAIJI, SANSKRIT = {}, {}
NEEDED = set()
RANGES = set()

def download(repo, rev, name, sha):
    path = CACHE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    def valid(b):
        return hashlib.sha1(f'blob {len(b)}\0'.encode() + b).hexdigest() == sha
    if path.is_file():
        data = path.read_bytes()
        if valid(data): return data
    url = f'https://raw.githubusercontent.com/cbeta-org/{repo}/{rev}/{name}'
    with urllib.request.urlopen(url, timeout=90) as response:
        data = response.read()
    if not valid(data):
        raise ValueError(f'CBETA asset checksum mismatch: {name}')
    path.write_bytes(data)
    return data

def cmap_ranges(buf):
    """Supplementary-plane code points in the official TrueType cmap."""
    u16 = lambda off: struct.unpack_from('>H', buf, off)[0]
    u32 = lambda off: struct.unpack_from('>I', buf, off)[0]
    cmap = next(u32(12 + i * 16 + 8) for i in range(u16(4))
                if buf[12 + i * 16:16 + i * 16] == b'cmap')
    result = []
    for i in range(u16(cmap + 2)):
        record = cmap + 4 + i * 8
        if u16(record) not in (0, 3): continue
        off = cmap + u32(record + 4)
        if u16(off) != 12: continue
        for k in range(u32(off + 12)):
            start, end, glyph = struct.unpack_from('>III', buf, off + 16 + k * 12)
            if glyph == 0: start += 1
            if start <= end: result.append((start, end))
    return {cp for start, end in result for cp in range(start, end + 1)}

def covered(text):
    return all(ord(c) in RANGES for c in text)

def prepare_assets():
    global GAIJI, SANSKRIT, RANGES
    woff = download('cbeta-fonts', FONT_REV, 'CBETASupplement.woff2', '1fcfc607212934858275a943ed962d4053e30c7e')
    ttf = download('cbeta-fonts', FONT_REV, 'CBETASupplement.ttf', '32e2358a58a936c54cf05515d4540a13626f4ef8')
    RANGES = cmap_ranges(ttf)
    print(f'CBETA font coverage of U+2D860: {covered(chr(0x2D860))}')
    font = PUBLIC / 'fonts/CBETASupplement.woff2'
    font.parent.mkdir(parents=True, exist_ok=True)
    font.write_bytes(woff)
    GAIJI = json.loads(download('cbeta_gaiji', MAP_REV, 'cbeta_gaiji.json', 'ceed666a688b45ad71d1beff562213d8653a392b'))
    SANSKRIT = json.loads(download('cbeta_gaiji', MAP_REV, 'cbeta_sanskrit.json', 'a776628029226fead2f19fd085824917b8f94f17'))
    print(f'CBETA glyph audit: {len(GAIJI)} Han mappings, {len(SANSKRIT)} Sanskrit mappings')
    found = [key for key, value in GAIJI.items() if value.get('uni_char') == chr(0x2D860)]
    print(f'CBETA U+2D860 dictionary IDs: {found}')

def unicode_from(value):
    return ''.join(chr(int(n, 16)) for n in re.findall(r'U\+([0-9A-Fa-f]+)', value or ''))

def private(text):
    return any(0xE000 <= ord(c) <= 0xF8FF or 0xF0000 <= ord(c) <= 0xFFFFD
               or 0x100000 <= ord(c) <= 0x10FFFD for c in text)

def marker(id, fallback):
    if not ID_RE.fullmatch(id):
        return fallback or '□'
    NEEDED.add(id)
    fallback = (fallback or '[' + id + ']').replace('⟧', '').replace('⟦', '').replace('|', '｜')
    return f'⟦{id}|{fallback}⟧'

def resolve(id, exact='', composition='', original=''):
    id = id.upper()
    if id.startswith(('SD-', 'RJ-')):
        item = SANSKRIT.get(id, {})
        return marker(id, item.get('romanized') or item.get('uni_char') or item.get('symbol') or '[' + id + ']')
    item = GAIJI.get(id, {})
    exact = exact or item.get('uni_char') or unicode_from(item.get('unicode'))
    if not exact and original and not private(original) and len(original) == 1 and original != '□':
        exact = original
    if exact and not private(exact):
        if any(ord(c) > 0xFFFF for c in exact) and RANGES and not covered(exact) and ID_RE.fullmatch(id):
            return marker(id, exact)
        return exact
    norm = item.get('norm_uni_char') or item.get('norm_big5_char')
    return marker(id, norm or composition or item.get('composition') or '[' + id + ']')

def save_image(id):
    prefix = id[:2]
    repo, rev = IMAGES[prefix]
    folder = id[2:4] if prefix == 'CB' else id[3:5]
    path = PUBLIC / 'gaiji' / (id + '.gif')
    if path.exists() and path.read_bytes()[:6] in (b'GIF87a', b'GIF89a'):
        return True
    url = f'https://raw.githubusercontent.com/cbeta-org/{repo}/{rev}/{folder}/{id}.gif'
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            data = response.read()
        if data[:6] not in (b'GIF87a', b'GIF89a'):
            return False
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return True
    except Exception:
        return False

def finish_assets():
    # Detect already-encoded supplementary-plane characters that are absent
    # from the font in existing reader data, without rewriting any source.
    direct = {}
    if RANGES:
        reverse = {v.get('uni_char'): k for k, v in GAIJI.items()
                   if v.get('uni_char') and len(v['uni_char']) == 1
                   and ord(v['uni_char']) > 0xFFFF and ID_RE.fullmatch(k)
                   and not covered(v['uni_char'])}
        if reverse:
            for filename in (PUBLIC / 'canon/qianlong').rglob('*.json'):
                for char in set(re.findall(r'[\U00020000-\U000323AF]', filename.read_text(encoding='utf-8'))):
                    if char in reverse:
                        direct[char] = reverse[char]
            for filename in (PUBLIC / 'canon/jiaxing').rglob('*.json'):
                for char in set(re.findall(r'[\U00020000-\U000323AF]', filename.read_text(encoding='utf-8'))):
                    if char in reverse:
                        direct[char] = reverse[char]
    NEEDED.update(direct.values())
    manifest = PUBLIC / 'gaiji/direct.json'
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(direct, ensure_ascii=False), encoding='utf-8')
    ids = sorted(NEEDED)
    with ThreadPoolExecutor(max_workers=12) as pool:
        ok = sum(pool.map(save_image, ids))
    print(f'CBETA glyph audit: {len(ids)} original glyphs requested, {ok} images available; remainder display official fallback text or IDs.')
