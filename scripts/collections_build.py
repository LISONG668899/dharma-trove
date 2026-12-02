# -*- coding: utf-8 -*-
"""Build the pinned OpenPecha collections into the existing canon format.

Optional local archives: python scripts/collections_build.py --source-dir <folder>
Otherwise download the exact source commit once to a Git-ignored cache.
"""
import argparse
import hashlib
import json
import re
import shutil
import tempfile
import urllib.request
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from canon_build import build_index

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = Path(__file__).with_name("collections_sources.json")
CACHE = ROOT / ".cache" / "collections"
CANON = ROOT / "docs" / "public" / "canon"
TARGET = 20000
TIBETAN = re.compile(r"[\u0f40-\u0fbc]")
PAGE = re.compile(
    r"(?m)^\s+start:\s*(\d+)\s*\n\s+end:\s*(\d+)\s*\n\s+imgnum:\s*(\d+)\s*$"
)
FOREIGN = re.compile(r"[^\u0f00-\u0fff\s]+")
DIGITS = str.maketrans("0123456789", "༠༡༢༣༤༥༦༧༨༩")

# 部分 TEI 录入本（多罗那他全集第11、12卷，龙钦巴全集第17、18卷各一篇）沿用了 Sambhota 旧字体
# Dedris-a 的字码：辅音与叠字仍是 ASCII 字符（如 :)3 = འཇམ、2ཞུ$? = བཞུགས），元音与点号已是 Unicode。
# 对照表取自 buda-base/py-tiblegenc 的 Dedris-a 字体表。整篇记录命中足够多的旧字码特征才转换，
# 并跳过页码标记、图片占位符等真正的西文。
DEDRIS = json.loads(MANIFEST.with_name("sources").joinpath("dedris-a.json").read_text(encoding="utf-8"))
DEDRIS_SIGN = re.compile(r"[\x21-\x7e][ཱ-྄་]|[ཱ-྄][\x21-\x7e]")
DEDRIS_KEEP = re.compile(r"-*\s*PAGE\b\s*(?:\\#\s*\"[^\"]*\"\s*)?-*\s*\d*\s*-*(?:\s*-*\s*(?:PAGE\b)?\s*\d+\s*-+)*|EMBED\s+\S+|\\[A-Za-z]+|[A-Za-z]{4,}[\w.]*")


def is_dedris(text):
    return len(DEDRIS_SIGN.findall(text)) >= 20


def from_dedris(text):
    out, last = [], 0
    for match in DEDRIS_KEEP.finditer(text):
        out.append("".join(DEDRIS.get(c, c) for c in text[last:match.start()]))
        out.append(match.group(0))
        last = match.end()
    out.append("".join(DEDRIS.get(c, c) for c in text[last:]))
    return "".join(out)


def unswap_tsheg(text):
    """另一种录入错误：点号 ་ 被录成 པ，而 པ 被录成 ༌（策勒全集第5、6卷，贝诺法王全集第4卷）。

    只在点号极少、པ 异常多的段落里对调，正常段落不动。
    """
    if text.count("པ") > 8 and text.count("་") * 3 < text.count("པ"):
        return text.translate({ord("པ"): "་", ord("༌"): "པ"})
    return text


def clean_ocr(text):
    """Remove foreign OCR artefacts without changing any original Tibetan character.

    Standalone Arabic numbers can be real printed page/section numbers.
    Keep their numeric value in Tibetan notation; remove numbers embedded
    in an unrecognised glyph sequence. Do not guess missing Tibetan letters.
    """
    def replace(match):
        token = match.group()
        start, end = match.span()
        left = text[start - 1] if start else ""
        right = text[end] if end < len(text) else ""
        # Keep separately delimited decimal numbers. A digit touching a
        # Tibetan letter (or a foreign word/symbol) is a likely OCR artefact.
        if token.isascii() and token.isdigit() and (
            not left or left.isspace() or left in "།༎༏༐༑༔"
        ) and (
            not right or right.isspace() or right in "།༎༏༐༑༔"
        ):
            previous = text[:start].rstrip()[-1:]
            following = text[end:].lstrip()[:1]
            # A number separated by whitespace may still be part of a
            # multi-token foreign OCR fragment (e.g. abc 123 def).
            if all(not ch or "\u0f00" <= ch <= "\u0fff"
                   for ch in (previous, following)):
                return token.translate(DIGITS)
        # Keep a visual boundary between two letter clusters, except when
        # the following character is a Tibetan vowel/subjoined mark.
        if TIBETAN.fullmatch(left) and TIBETAN.fullmatch(right):
            if unicodedata.category(right) not in ("Mn", "Mc", "Me"):
                return " "
        return ""

    cleaned = FOREIGN.sub(replace, text)
    cleaned = re.sub(r"[^\S\n]+", " ", cleaned)
    cleaned = re.sub(r" *\n *", "\n", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def normalize_tibetan_layout(text):
    """Normalise spacing only, without changing the source Tibetan glyphs.

    Each stored paragraph already represents one source scan page. Its OCR
    line wraps should not create additional blank lines in the flowing text.
    Keep paired shad marks and counters together with a non-breaking space.
    """
    text = re.sub(r"\s+", " ", text).strip()
    # Separate OCR boxes sometimes split the opening headmark cluster.
    text = re.sub(r"(?<=[༄༅༆༇]) +(?=[༄༅༆༇།༎])", "", text)
    # A space between two shads is traditional. Keep it a fixed width and
    # prevent an isolated shad at the beginning of the following line.
    text = re.sub(r"(?<=[།༎༏༐༑༔]) +(?=[།༎༏༐༑༔])", "\u00a0", text)
    text = re.sub(r"(?<=[༈༉༊]) +(?=[།༎])", "\u00a0", text)
    text = re.sub(r"(?<=[༠-༩]) +(?=[༄༅༆༇༈༉༊])", "\u00a0", text)
    # Tsheg itself is the syllable delimiter; extra ASCII space beside it
    # is unnecessary. Keep every original tsheg, including repeated ones.
    text = re.sub(r"(?<=[་༌]) +(?=[་༌\u0f40-\u0f6c])", "", text)
    text = re.sub(r"(?<=[\u0f40-\u0f6c\u0f71-\u0f84\u0f90-\u0fbc]) +(?=[་༌])", "", text)
    # A clear base/subjoined consonant followed by a vowel or subjoined
    # character forms one glyph cluster. Never attach isolated marks to
    # punctuation or invent a missing consonant.
    text = re.sub(r"(?<=[\u0f40-\u0f6c\u0f90-\u0fbc]) +(?=[\u0f71-\u0f84\u0f90-\u0fbc])", "", text)
    return text


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def archive_for(collection, directory):
    if collection.get("format") in ("local", "local-works"):
        # 仓库内自带的源文件（如第三世噶玛巴全集：由排印原稿转出），按 sha256 校验
        path = ROOT / collection["source"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != collection["source_sha256"]:
            raise ValueError(f"Source checksum mismatch: {path}")
        return path
    if collection.get("format") == "tei":
        return tei_archive_for(collection, directory)
    identifier = collection["id"]
    commit = collection["commit"]
    if directory:
        for filename in (f"{identifier}-master.zip", f"{identifier}-{commit}.zip"):
            candidate = directory / filename
            if candidate.is_file():
                return candidate
        raise FileNotFoundError(f"Missing source archive: {identifier}")
    CACHE.mkdir(parents=True, exist_ok=True)
    destination = CACHE / f"{identifier}-{commit}.zip"
    if destination.is_file():
        return destination
    url = f"https://codeload.github.com/OpenPecha-Data/{identifier}/zip/{commit}"
    print(f"Downloading pinned OpenPecha source {identifier} ({commit})", flush=True)
    partial = destination.with_suffix(".part")
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "DharmaTrove-collections"})
        with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as output:
            shutil.copyfileobj(response, output)
        with zipfile.ZipFile(partial) as archive:
            if archive.comment.decode("ascii") != commit:
                raise ValueError(f"Unexpected source commit: {identifier}")
        partial.replace(destination)
    finally:
        partial.unlink(missing_ok=True)
    return destination


def verified(archive, path, expected=None, git_sha=None):
    raw = archive.read(path)
    if expected:
        actual = hashlib.sha256(raw).hexdigest()
        valid = actual == expected
    elif git_sha:
        actual = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
        valid = actual == git_sha
    else:
        valid = False
    if not valid:
        raise ValueError(f"Source hash mismatch: {path}")
    return raw.decode("utf-8")


def tei_archive_for(collection, directory):
    filename = collection["archive"]
    expected = collection["archive_sha256"]
    if directory:
        destination = directory / filename
    else:
        CACHE.mkdir(parents=True, exist_ok=True)
        destination = CACHE / filename
        if not destination.is_file():
            partial = destination.with_suffix(".part")
            try:
                request = urllib.request.Request(collection["url"], headers={"User-Agent": "DharmaTrove-collections"})
                with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as stream:
                    shutil.copyfileobj(response, stream)
                if hashlib.sha256(partial.read_bytes()).hexdigest() != expected:
                    raise ValueError("TEI archive hash mismatch")
                partial.replace(destination)
            finally:
                partial.unlink(missing_ok=True)
    if hashlib.sha256(destination.read_bytes()).hexdigest() != expected:
        raise ValueError("TEI archive hash mismatch")
    return destination


def build_tei_record_collection(collection, archive_path, output):
    """Keep source record boundaries and IDs; titles are source-derived incipits."""
    ns = {"t": "http://www.tei-c.org/ns/1.0"}
    catalog = []
    all_pages = 0
    omitted = []
    fixes = {}
    if collection.get("fixes"):
        for record, n, wrong, right in json.loads((ROOT / collection["fixes"]).read_text(encoding="utf-8")):
            fixes.setdefault((record, n), []).append((wrong, right))
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        for volume in collection["volumes"]:
            n, base = volume["number"], volume["base"]
            prefix = f'{collection["archive_root"]}/{collection["id"]}/{base}/{base}'
            files = sorted(name for name in names
                           if re.fullmatch(re.escape(prefix) + r"-\d+\.xml", name))
            if not files:
                raise ValueError(f"No TEI records: {base}")
            section = f"པོད་{str(n).translate(DIGITS)}།"
            for filename in files:
                root = ET.fromstring(archive.read(filename))
                licence = root.find(".//t:licence", ns)
                if licence is None or licence.get("target") != "http://creativecommons.org/licenses/by/3.0/":
                    raise ValueError(f"Unexpected TEI license: {filename}")
                record = Path(filename).stem
                paras = []
                pages = root.findall(".//t:body//t:p", ns)
                legacy = is_dedris("".join("".join(page.itertext()) for page in pages))
                for page in pages:
                    all_pages += 1
                    body = "".join(page.itertext()).strip()
                    body = unswap_tsheg(from_dedris(body) if legacy else body)
                    for wrong, right in fixes.get((record, page.get("n", "")), []):
                        # 与八蚌本互校所得的个别录入错字：错形在全书仅一两见，只换本页这一处
                        body = re.sub(r"(?<![\u0f40-\u0fbc])" + re.escape(wrong) + r"(?![\u0f40-\u0fbc])", right, body, count=1)
                    if body:
                        paras.append([f"{section} {record} · {page.get('n', '')}", body])
                if not paras and record in collection.get("empty_records", []):
                    omitted.append(record)
                    continue
                if not paras or not any(TIBETAN.search(body) for _, body in paras):
                    raise ValueError(f"No Tibetan text: {record}")
                title = root.findtext(".//t:titleStmt/t:title", default="", namespaces=ns).strip()
                title = normalize_tibetan_layout(title) if title else record
                chunks, chunk, size = [], [], 0
                for para in paras:
                    if chunk and size >= TARGET:
                        chunks.append(chunk)
                        chunk, size = [], 0
                    chunk.append(para)
                    size += len(para[1])
                if chunk:
                    chunks.append(chunk)
                folder = output / record
                folder.mkdir()
                parts = []
                for i, chunk in enumerate(chunks, 1):
                    cleaned = [[label, normalize_tibetan_layout(body)] for label, body in chunk]
                    dump(folder / f"{i}.json", {"t": record, "p": i, "paras": cleaned})
                    parts.append([str(n), chunk[0][0]])
                catalog.append({"t": record, "toh": "", "title": title,
                                "sec": section, "parts": parts, "volume": n,
                                "edition": collection["edition"]})
    if collection.get("titles"):
        # 本站整理的篇名：{记录号: [藏文篇名, 中文译名]}，供卷目录显示；正文与 title 字段不变
        titles = json.loads((ROOT / collection["titles"]).read_text(encoding="utf-8"))
        for entry in catalog:
            bo, zh = titles.get(entry["t"], ["", ""])
            if bo:
                entry["bo"] = bo
            if zh:
                entry["zh"] = zh
    if (len(catalog) + len(omitted) != collection["records"] or all_pages != collection["pages"]
            or sorted(omitted) != sorted(collection.get("empty_records", []))):
        raise ValueError(f"TEI record/page count mismatch: {collection['id']}")
    print(f'{collection["zh"]}: {len(collection["volumes"])} volumes, '
          f'{len(catalog)} readable TEI records, {all_pages} page segments; {len(omitted)} empty records', flush=True)
    return catalog


def build_tei_collection(collection, archive_path, output):
    ns = {"t": "http://www.tei-c.org/ns/1.0"}
    catalog = []
    total = 0
    records = 0
    all_pages = 0
    with zipfile.ZipFile(archive_path) as archive:
        for volume in collection["volumes"]:
            base = volume["base"]
            n = volume["number"]
            archive_root = collection.get("archive_root", "PalriParkhang")
            source_volume = volume.get("source_volume", base)
            prefix = f'{archive_root}/{collection["id"]}/{source_volume}/'
            if volume.get("source_volume"):
                filename = prefix + base + ".xml"
                files = [filename] if filename in archive.namelist() else []
            else:
                files = sorted(name for name in archive.namelist()
                               if re.fullmatch(re.escape(prefix + base) + r"-\d+\.xml", name))
            if not files:
                raise ValueError(f"No TEI records: {base}")
            paras = []
            for filename in files:
                root = ET.fromstring(archive.read(filename))
                licence = root.find(".//t:licence", ns)
                if licence is None or licence.get("target") != "http://creativecommons.org/licenses/by/3.0/":
                    raise ValueError(f"Unexpected TEI license: {filename}")
                records += 1
                record = Path(filename).stem
                pages = root.findall(".//t:body//t:p", ns)
                legacy = is_dedris("".join("".join(page.itertext()) for page in pages))
                for page in pages:
                    all_pages += 1
                    body = "".join(page.itertext()).strip()
                    body = unswap_tsheg(from_dedris(body) if legacy else body)
                    if collection.get("strip_tei_control_markers"):
                        # Verified DharmaDownload record-opening control tokens only.
                        body = re.sub(r"^(?:#\$|\$\$)\s*", "", body)
                    if not body:
                        continue
                    # TEI paragraph numbers restart in each source record,
                    # so retain both identifiers rather than invent folios.
                    section = volume.get("section_title", f"པོད་{str(n).translate(DIGITS)}།")
                    label = f"{section} {record} · {page.get('n', '')}"
                    paras.append([label, body])
            if not paras or not any(TIBETAN.search(body) for _,body in paras):
                raise ValueError(f"No Tibetan text: {base}")
            chunks, chunk, size = [], [], 0
            for para in paras:
                if chunk and size >= TARGET:
                    chunks.append(chunk)
                    chunk, size = [], 0
                chunk.append(para)
                size += len(para[1])
            if chunk:
                chunks.append(chunk)
            folder = output / base
            folder.mkdir()
            parts = []
            for i, chunk in enumerate(chunks, 1):
                # The TEI is typed text, not OCR: do not discard punctuation
                # or non-Tibetan characters that may carry editorial meaning.
                cleaned = [[label, normalize_tibetan_layout(body)] for label, body in chunk]
                dump(folder / f"{i}.json", {"t": base, "p": i, "paras": cleaned})
                parts.append([str(n), chunk[0][0]])
            volume_title = volume.get("section_title", f"པོད་{str(n).translate(DIGITS)}།")
            catalog.append({"t": base, "toh": "", "title": f'{collection["bo"]} {volume_title}',
                            "sec": volume_title, "parts": parts, "volume": n})
            total += len(paras)
    if records != collection["records"] or all_pages != collection["pages"]:
        raise ValueError(f"TEI record/page count mismatch: {collection['id']}")
    print(f'{collection["zh"]}: {len(catalog)} volumes, {records} TEI records, {total} nonempty page segments', flush=True)
    return catalog


def build_local_collection(collection, source_path, output):
    """仓库自带源文件：{volumes:[{number, base, pages:[[图号, 文本, 来源], ...]}]}。

    来源为 pdf 的页面是排印原稿转出的 Unicode 文字，只做空格规范；
    来源为 ocr 的页面（原稿缺页）与其他合集一样先清理 OCR 杂字。
    """
    import gzip
    data = json.loads(gzip.decompress(source_path.read_bytes()).decode("utf-8"))
    catalog, count = [], 0
    for volume in data["volumes"]:
        n, base = volume["number"], volume["base"]
        paras = []
        for number, body, origin in volume["pages"]:
            body = body.strip()
            if not TIBETAN.search(body):
                continue
            body = clean_ocr(body) if origin == "ocr" else body
            paras.append([f"པོད་{str(n).translate(DIGITS)}། {number}", normalize_tibetan_layout(body)])
        chunks, chunk, size = [], [], 0
        for para in paras:
            if chunk and size >= TARGET:
                chunks.append(chunk)
                chunk, size = [], 0
            chunk.append(para)
            size += len(para[1])
        if chunk:
            chunks.append(chunk)
        folder = output / base
        folder.mkdir()
        parts = []
        for i, chunk in enumerate(chunks, 1):
            dump(folder / f"{i}.json", {"t": base, "p": i, "paras": chunk})
            parts.append([str(n), chunk[0][0]])
        volume_title = f"པོད་{str(n).translate(DIGITS)}།"
        catalog.append({"t": base, "toh": "", "title": f'{collection["bo"]} {volume_title}',
                        "sec": volume_title, "parts": parts, "volume": n})
        count += len(paras)
    print(f'{collection["zh"]}: {len(catalog)} volumes, {count} Tibetan pages, '
          f'{sum(len(e["parts"]) for e in catalog)} reader sections', flush=True)
    return catalog


def build_local_works(collection, source_path, output):
    """仓库自带、已按篇分好的源文件（如《珍宝教授藏》PKTC 录入本）：一篇一个阅读条目。

    {volumes:[{number, letter, works:[{order, title, zh, paras:[[页码, 文本], ...]}]}]}
    文本里的 \ue001…\ue002 是小字注释，原样保留给阅读页。
    """
    import gzip
    data = json.loads(gzip.decompress(source_path.read_bytes()).decode("utf-8"))
    catalog, count = [], 0
    for volume in data["volumes"]:
        n = volume["number"]
        vol_label = f"པོད་{str(n).translate(DIGITS)}།"
        for w in volume["works"]:
            t = w.get("t") or f"GD{n:02d}-{w['order']:02d}"
            paras = []
            for page, body in w["paras"]:
                body = normalize_tibetan_layout(body.strip())
                if not TIBETAN.search(body):
                    continue
                paras.append([f"{vol_label} {page}".strip(), body])
            chunks, chunk, size = [], [], 0
            for para in paras:
                if chunk and size >= TARGET:
                    chunks.append(chunk)
                    chunk, size = [], 0
                chunk.append(para)
                size += len(para[1])
            if chunk:
                chunks.append(chunk)
            folder = output / t
            folder.mkdir()
            parts = []
            for i, chunk in enumerate(chunks, 1):
                dump(folder / f"{i}.json", {"t": t, "p": i, "paras": chunk})
                parts.append([str(n), chunk[0][0]])
            catalog.append({"t": t, "toh": "", "title": w["title"], "zh": w.get("zh", ""),
                            "sec": vol_label, "parts": parts, "volume": n})
            count += len(paras)
    print(f'{collection["zh"]}: {len(catalog)} works, {count} paragraphs, '
          f'{sum(len(e["parts"]) for e in catalog)} reader sections', flush=True)
    return catalog



def add_supplement(collection, catalog, output):
    """电子底本缺的部分另由仓库内的补充源文件补上（如所知藏第一品自释），插在指定位置之后。

    源文件格式同 build_local_collection；段首标签为“分节名 + 页码”，供 pg= 跳转。
    """
    sup = collection.get("supplement")
    if not sup:
        return catalog
    import gzip
    path = ROOT / sup["source"]
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sup["source_sha256"]:
        raise ValueError(f"Source checksum mismatch: {path}")
    data = json.loads(gzip.decompress(raw).decode("utf-8"))
    added = []
    for volume in data["volumes"]:
        base, section = volume["base"], sup["section_title"]
        paras = [[f"{section} {number}", normalize_tibetan_layout(body.strip())]
                 for number, body, _ in volume["pages"] if TIBETAN.search(body)]
        chunks, chunk, size = [], [], 0
        for para in paras:
            if chunk and size >= TARGET:
                chunks.append(chunk)
                chunk, size = [], 0
            chunk.append(para)
            size += len(para[1])
        if chunk:
            chunks.append(chunk)
        folder = output / base
        folder.mkdir()
        parts = []
        for i, chunk in enumerate(chunks, 1):
            dump(folder / f"{i}.json", {"t": base, "p": i, "paras": chunk})
            parts.append([str(volume["number"]), chunk[0][0]])
        added.append({"t": base, "toh": "", "title": f'{collection["bo"]} {section}',
                      "sec": section, "parts": parts, "volume": volume["number"]})
        print(f'{collection["zh"]}: supplement {base}, {len(paras)} pages', flush=True)
    at = sup.get("after", len(catalog))
    return catalog[:at] + added + catalog[at:]

def build_collection(collection, archive_path, output):
    if collection.get("format") == "local-works":
        return build_local_works(collection, archive_path, output)
    if collection.get("format") == "local":
        return build_local_collection(collection, archive_path, output)
    if collection.get("record_entries"):
        return build_tei_record_collection(collection, archive_path, output)
    if collection.get('format') == 'tei':
        catalog = build_tei_collection(collection, archive_path, output)
        return add_supplement(collection, catalog, output)
    catalog = []
    count = 0
    omitted = 0
    with zipfile.ZipFile(archive_path) as archive:
        if archive.comment.decode("ascii") != collection["commit"]:
            raise ValueError(f"Source commit mismatch: {archive_path}")
        prefix = next(n.rsplit("/", 1)[0] + "/" for n in archive.namelist()
                      if n.endswith(f'/{collection["id"]}.opf/meta.yml'))
        for volume in collection["volumes"]:
            base = volume["base"]
            n = volume["number"]
            text = verified(archive, prefix + f"base/{base}.txt", volume.get("text_sha256"), volume.get("text_git_sha1"))
            pagination = verified(archive, prefix + f"layers/{base}/Pagination.yml", volume.get("pages_sha256"), volume.get("pages_git_sha1"))
            if collection.get("pagination") == "legacy-four-newlines":
                # Old exports reset positions after 1000 images; the base
                # itself retains one four-newline separator per recorded page.
                records = sorted((int(i), int(a), int(b)) for i,a,b in re.findall(
                    r"(?m)^    imgnum: (\d+)\n    reference: [^\n]+\n    span:\n      start: (\d+)\n      end: (\d+)", pagination))
                blocks = text.split("\n\n\n\n")
                if not records or len(records) != len(blocks) or len({i for i,_,_ in records}) != len(records):
                    raise ValueError(f"Legacy page count mismatch: {base}")
                for k, ((number, start, end), block) in enumerate(zip(records, blocks)):
                    # One reset record has an invalid span; all ordinary
                    # records must match the exact length (final LF excluded).
                    expected = len(block) - (1 if k == len(blocks)-1 and block.endswith("\n") else 0)
                    if number % 1000 != 1 or number == 1:
                        if end-start+1 != expected:
                            raise ValueError(f"Legacy page length mismatch: {base}/{number}")
                page_bodies = [(number, block) for (number,_,_),block in zip(records,blocks)]
            else:
                pages = sorted((int(a), int(b), int(i)) for a,b,i in PAGE.findall(pagination))
                if not pages or pages[0][0] != 0 or pages[-1][1] != len(text)-1:
                    raise ValueError(f"Pagination boundaries do not cover {base}")
                if any(a > b or next_a != b+1 for (a,b,_),(next_a,_,_) in zip(pages,pages[1:])):
                    raise ValueError(f"Pagination gaps or overlap in {base}")
                page_bodies = [(number, text[start:end+1]) for start,end,number in pages]
            paras = []
            for number, raw_body in page_bodies:
                body = raw_body.strip()
                if number <= volume["intro"] or not TIBETAN.search(body):
                    omitted += 1
                    continue
                label = f"པོད་{str(n).translate(DIGITS)}། {number}"
                paras.append([label, body])
            if not paras:
                raise ValueError(f"No Tibetan pages in {base}")
            chunks, chunk, size = [], [], 0
            for para in paras:
                if chunk and size >= TARGET:
                    chunks.append(chunk)
                    chunk, size = [], 0
                chunk.append(para)
                size += len(para[1])
            if chunk:
                chunks.append(chunk)
            folder = output / base
            folder.mkdir()
            parts = []
            for i, chunk in enumerate(chunks, 1):
                # Partition using the original text lengths so published URLs and
                # page/section boundaries remain stable after cleanup.
                cleaned = [[label, normalize_tibetan_layout(clean_ocr(body))] for label, body in chunk]
                dump(folder / f"{i}.json", {"t":base,"p":i,"paras":cleaned})
                parts.append([str(n), chunk[0][0]])
            volume_title = f"པོད་{str(n).translate(DIGITS)}།"
            catalog.append({"t": base, "toh": "", "title": f'{collection["bo"]} {volume_title}',
                            "sec":volume_title,"parts":parts,"volume":n})
            count += len(paras)
    print(f'{collection["zh"]}: {len(catalog)} volumes, {count} Tibetan pages, '
          f'{sum(len(e["parts"]) for e in catalog)} reader sections; skipped {omitted} scan-intro/non-Tibetan pages', flush=True)
    return catalog


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path)
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    CANON.mkdir(parents=True, exist_ok=True)
    groups = {}
    for collection in manifest:
        groups.setdefault(collection["key"], []).append(collection)
    for key, collections in groups.items():
        with tempfile.TemporaryDirectory(prefix="collection-", dir=CANON.parent) as temporary:
            output = Path(temporary) / key
            output.mkdir()
            catalog = []
            for collection in collections:
                archive = archive_for(collection, args.source_dir)
                entries = build_collection(collection, archive, output)
                if collection.get("alternate"):
                    for entry in entries:
                        entry["alternate"] = True
                if key == "rinchen-terdzod" and collection.get("format") != "tei":
                    for entry in entries:
                        entry["edition"] = "八蚌OCR对勘本" if entry["volume"] <= 54 else "八蚌OCR补充本"
                catalog.extend(entries)
                if args.source_dir and collection.get("format") not in ("local", "local-works"):
                    CACHE.mkdir(parents=True, exist_ok=True)
                    cached = CACHE / (collection["archive"] if collection.get("format") == "tei" else f'{collection["id"]}-{collection["commit"]}.zip')
                    if archive.resolve() != cached.resolve():
                        shutil.copy2(archive, cached)
            dump(output / "catalog.json", catalog)
            # Preserve older reader URLs without duplicating their text in search.
            build_index(str(output), [entry for entry in catalog if not entry.get("alternate")])
            target = CANON / key
            if target.exists():
                shutil.rmtree(target)
            output.replace(target)


if __name__ == "__main__":
    main()
