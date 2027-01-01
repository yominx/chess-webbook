#!/usr/bin/env python3
"""books/ 의 Markdown 원고로 웹북 HTML을 만든다. (Python 3.11 이상, 추가 설치 없음)

  python build.py          HTML 생성
  python build.py --check  생성하지 않고, 원고와 현재 HTML이 일치하는지만 검사
"""
import base64, html, json, re, sys, tomllib
from pathlib import Path
from tools import notation

ROOT = Path(__file__).resolve().parent
VIEWER = ROOT / "viewer"
RAW = re.compile(r"</?(p|div|section|aside|figure|table|nav|h\d|img|ul|ol|hr)\b|<!--")
OCR_NOTE = ('<p class="ocr-note">교정 전 원문입니다. 스캔을 자동으로 읽은 글이라 오자와 잘못 읽은 기보가 있습니다. '
            '본문과 대조하지 못한 수순은 쪽별 SAN 목록에서 볼 수 있습니다. 정확한 글은 장 끝의 원서 스캔에서 확인하세요.<br><span lang="en">Uncorrected OCR text: expect errors, '
            'especially in the moves. Unmatched replay moves are listed by page in SAN. See the scan linked at the end of the chapter.</span></p>')
MIME = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp", ".svg": "svg+xml"}


class SourceError(Exception):
    pass


def read(path):
    return path.read_text(encoding="utf-8")


def data_uri(path):
    return f"data:image/{MIME[path.suffix.lower()]};base64," + base64.b64encode(path.read_bytes()).decode()


# ---------- 문장 안 문법 ----------
def inline(t):
    t = re.sub(r"\[\[p(\d+)\]\]", r'<span class="pg" id="p\1" data-p="\1">\1</span>', t)
    t = re.sub(r"\[\^(\d+)-(\d+)\]", r'<sup class="fr"><a href="#fn\1-\2" id="fr\1-\2">[\2]</a></sup>', t)
    t = re.sub(r"\{#([\w-]+)\}", r'<span id="\1"></span>', t)
    t = re.sub(r"\[([^\[\]]*)\]\(m:(\d+)\.(\d+)( pl)?\)",
               lambda m: f'<a class="mv" data-l="{m[2]}" data-i="{m[3]}"' + (' data-pl="1"' if m[4] else "") + f">{m[1]}</a>", t)
    t = re.sub(r"\[([^\[\]]*)\]\(#([\w-]+)\)", r'<a class="xr" href="#\2">\1</a>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", t)


ATTRS = re.compile(r" \{((?:p=\d+|#[\w-]+|\.[\w.-]+)(?: (?:p=\d+|#[\w-]+|\.[\w.-]+))*)\}$")


def text_block(b, page):
    """제목(##, ###)과 문단. page 가 None 이면 쪽 번호 속성을 넣지 않는다."""
    tag = "p"
    for mark, name in (("### ", "h3"), ("## ", "h2")):
        if b.startswith(mark):
            tag, b = name, b[len(mark):]
            break
    ident = cls = ""
    if m := ATTRS.search(b):
        b = b[: m.start()]
        for x in m[1].split():
            if x.startswith("p="):
                page = x[2:]
            elif x[0] == "#":
                ident = f' id="{x[1:]}"'
            else:
                cls = f' class="{x[1:].replace(".", " ")}"'
    p = f' data-p="{page}"' if page is not None else ""
    return f"<{tag}{p}{ident}{cls}>{inline(b)}</{tag}>"


# ---------- ::: 묶음 ----------
def options(words):
    o = {"class": ""}
    for w in words:
        if w[0] == "#":
            o["id"] = w[1:]
        elif w[0] == ".":
            o["class"] += " " + w[1:].replace(".", " ")
        else:
            k, _, v = w.partition("=")
            o[k] = v
    return o


def board(o, body, page):
    fen, turn, cap = None, "", None
    for l in body:
        if l.startswith("fen: "):
            fen = l[5:]
        elif l.startswith("turn: "):
            turn = f'<span class="turn">{l[6:]}</span>'
        elif l:
            cap = inline(l)
    if fen is None or "id" not in o:
        raise SourceError("도해(::: board)에는 #id 와 fen: 이 있어야 합니다")
    line = ""
    if "line" in o:
        l, i = o["line"].split(".")
        line = f' data-l="{l}" data-i="{i}"'
    f = f' data-f="{fen}"'
    if page is None:
        head = f'class="dg{o["class"]}" id="{o["id"]}"{f}{line}'
    else:
        head = (f'data-p="{page}" id="{o["id"]}" style="--w:{o.get("w", "16.00")}em" class="dg{o["class"]}"{line}{f}'
                + "".join(f' data-{k}="{o[k]}"' for k in ("draw", "x") if k in o))
    capt = f"<figcaption>{cap or ''}{turn}</figcaption>" if cap is not None or turn else ""
    return f"<figure {head}>{capt}</figure>"


def moves(body):
    cap, rows = "", []
    for l in filter(None, body):
        if l.startswith("caption: "):
            cap = f"<caption>{inline(l[9:])}</caption>"
            continue
        c = [x.strip() for x in l.split("|")]
        if len(c) != 3:
            raise SourceError(f"기보표는 '번호 | 백 | 흑' 형식이어야 합니다: {l}")
        rows.append(f"<tr><th>{c[0]}</th><td>{inline(c[1])}</td><td>{inline(c[2])}</td></tr>")
    return f'<table class="sc">{cap}<tbody>{"".join(rows)}</tbody></table>'


def container(kind, words, body, page):
    o = options(words)
    page = o.get("p", page)
    p = f' data-p="{page}"' if page is not None else ""
    if kind == "board":
        return board(o, body, page)
    if kind == "moves":
        return moves(body)
    if kind in ("part", "title"):
        return f'<div class="sp {kind}"{p}>' + "".join(text_block(l, None) for l in body if l) + "</div>"
    if kind == "notes":
        out = []
        for l in filter(None, body):
            m = re.fullmatch(r"\[\^(\d+-(\d+))\]: (.*)", l)
            if not m:
                raise SourceError(f"각주는 '[^쪽-번호]: 내용' 형식이어야 합니다: {l}")
            out.append(f'<p id="fn{m[1]}"><a href="#fr{m[1]}">[{m[2]}]</a> {inline(m[3])}</p>')
        return f'<aside class="fns"{p}>{"".join(out)}</aside>'
    if kind == "toc":
        out = f'<div class="sp tocpage"{p}>'
        for l in filter(None, body):
            if l.startswith("## "):
                out += f'<h2 class="toc-h">{l[3:]}</h2>'
            else:
                m = re.fullmatch(r"( *)- \[(.*)\]\(#([\w-]+)\) (\d+)", l)
                if not m:
                    raise SourceError(f"목차 형식 오류: {l}")
                out += f'<a class="toc l{len(m[1]) // 2}" href="#{m[3]}"><span>{m[2]}</span><i>{m[4]}</i></a>'
        return out + "</div>"
    if kind == "index":
        out, opened = f'<div class="sp ixpage"{p}>', False
        for l in filter(None, body):
            if l.startswith("## "):
                out += f'<h2 class="toc-h">{l[3:]}</h2>'
            elif l.startswith("### "):
                out += ("</div>" if opened else "") + f'<h3 class="ix-h">{l[4:]}</h3><div class="ix">'
                opened = True
            else:
                m = re.fullmatch(r"- \[(.*)\]\(#([\w-]+)\) (.*)", l)
                if not m:
                    raise SourceError(f"찾아보기 형식 오류: {l}")
                out += f'<a class="chip" href="#{m[2]}"><b>{m[1]}</b><i>{m[3]}</i></a>'
        return out + ("</div>" if opened else "") + "</div>"
    raise SourceError(f"모르는 묶음: ::: {kind}")


# ---------- 장 ----------
def render(text, page, assets):
    """원고 본문을 HTML 줄 목록으로. page 는 시작 쪽(쪽 속성을 쓰지 않는 책은 None)."""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        l = lines[i]
        i += 1
        if not l.strip():
            continue
        if l.startswith("::: "):
            body = []
            while i < len(lines) and lines[i] != ":::":
                body.append(lines[i])
                i += 1
            if i == len(lines):
                raise SourceError(f"닫는 ::: 이 없습니다: {l}")
            i += 1
            kind, *words = l[4:].split()
            out.append(container(kind, words, body, page))
        elif m := re.fullmatch(r"\[\[page (\d+)\]\]", l):
            out.append(f'<div class="pgb"><span class="pg" id="p{m[1]}" data-p="{m[1]}">{m[1]}</span></div>')
        elif RAW.match(l):
            out.append(re.sub(r'src="(assets/[^"]+)"', lambda m: f'src="{data_uri(assets / m[1])}"', l))
        else:
            while i < len(lines) and lines[i].strip() and not l.startswith("#"):
                l += " " + lines[i]
                i += 1
            out.append(text_block(l, page))
        if page is not None and (pg := re.findall(r'class="pg" id="p(\d+)"', out[-1])):
            page = pg[-1]
    return out


def front_matter(path):
    m = re.match(r"\+\+\+\n(.*?)\n\+\+\+\n", t := read(path), re.S)
    if not m:
        raise SourceError("파일 맨 위에 +++ 머리 정보가 없습니다")
    return tomllib.loads(m[1]), t[m.end():]


def source_line(cfg, meta, rows):
    """장 끝에 붙이는 원문 출처."""
    s = cfg["source"] | meta.get("source", {})  # 장마다 대본이 다르면 머리 정보의 [source] 가 우선
    pages, link = "", s["link"]
    if s.get("show_pages"):
        first = meta["page"]
        last = max([first] + [int(x) for x in re.findall(r'class="pg" id="p(\d+)"', "".join(rows))])
        pages = f", {first}쪽" if first == last else f", {first}–{last}쪽"
        if "page_link" in s:
            link = s["page_link"].replace("{n}", str(first + s["page_offset"]))
    return (f'<p class="src">원문 출처: {s["credit"]}{pages} · '
            f'<a href="{html.escape(link)}" target="_blank" rel="noopener">{s["label"]} 보기</a></p>')


def about_page(folder, cfg):
    """books/책이름/about.md 로 책 소개와 평가 페이지를 만든다."""
    path = folder / "about.md"
    if not path.exists():
        return {}
    meta, body = front_matter(path)
    rows = []
    for b in re.split(r"\n{2,}", body.strip()):
        if b.startswith("- "):
            rows.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in b.split("\n")) + "</ul>")
        elif b.startswith("| "):
            cells = [[c.strip() for c in l.strip("| ").split("|")] for l in b.split("\n")]
            rows.append("<table>" + "".join(f"<tr><th>{inline(r[0])}</th>" + "".join(f"<td>{inline(c)}</td>" for c in r[1:]) + "</tr>" for r in cells) + "</table>")
        elif b.startswith("## "):
            rows.append(f"<h2>{inline(b[3:])}</h2>")
        else:
            rows.append(f"<p>{inline(b)}</p>")
    s, esc = cfg["source"], html.escape
    values = {
        "title": esc(cfg["title"]), "original": esc(meta["original"]), "author": esc(meta["author"]),
        "summary": esc(meta["summary"]), "level": esc(meta["level"]), "read": cfg["output"][0]["file"],
        "body": "\n".join(rows), "favicon": data_uri(VIEWER / "favicon-32.png"),
        "source": f'{s["credit"]} · <a href="{esc(s["link"])}">{s["label"]} 보기</a>',
        "theme_css": read(VIEWER / "theme.css"), "theme_js": read(VIEWER / "theme.js"),
    }
    return {f"about-{folder.name}.html": re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], read(VIEWER / "about.html"))}


def source_edition(folder, name, cfg, rows, translated, lines):
    """같은 장의 원문에 번역본과 동일한 도해 재생 위치를 연결한다."""
    path = folder / "original" / name
    if not path.exists():
        return None
    info, body = front_matter(path)
    # Already annotated English chapters can use the same rendered DOM in all modes.
    last = cfg["source"].get("translated_through")
    if last and info["page"] > last:
        return {"title": info["title"], "html": ""}
    boundary = f"[[p{last + 1}]]" if last else ""
    tail = ""
    if boundary and boundary in body:
        body, _ = body.split(boundary, 1)
        translated, tail = translated.split(f"[[page {last + 1}]]", 1)
        tail = f"\n\n[[page {last + 1}]]" + tail
    if info.get("ocr"):
        body = notation.ocr_moves(body, translated, lines, info["page"], cfg["source"].get("language") == "en")
    else:
        body = notation.annotate(body, folder, lines, name) + tail
    links = {}
    for row in rows:
        match = re.search(r'<figure [^>]*id="([^"]+)"[^>]*data-l="(\d+)" data-i="(\d+)"', row)
        if match:
            links[match[1]] = f" line={match[2]}.{match[3]}"
    body = re.sub(r"^::: board #([\w-]+)(?![\w-])(?!.* line=)",
                  lambda m: m[0] + links.get(m[1], ""), body, flags=re.M)
    # 원서 목차에 대응하는 번호 제목만 연결한다. 한국어판에서 추가한 소제목은 제외한다.
    headings = re.findall(r'<h[23] [^>]*id="(h\d+)"', "\n".join(rows))
    if headings and len(headings) == len(re.findall(r"^#{2,3} .+$", body, re.M)):
        ids = iter(headings)
        body = re.sub(r"^#{2,3} .+$", lambda m: m[0] + " {#" + next(ids) + "}", body, flags=re.M)
    source = render(body, str(info["page"]) if cfg["page_attrs"] else None, folder)
    source = notation.include_replays(source, rows, lines, info["page"])
    missing = set(notation.REPLAY.findall("".join(rows))) - set(notation.REPLAY.findall("".join(source)))
    if missing:
        raise SourceError(f"{name}: 원문 기보 누락 {sorted(missing)}")
    if info.get("ocr"):  # 교정 전 문자 인식본임을 독자에게 알린다
        source.insert(1 if source[0].startswith('<div class="pgb"') else 0, OCR_NOTE)
    return {"title": info["title"], "html": "\n".join(source)}


def build_book(folder):
    """{출력 파일명: HTML} 을 돌려준다."""
    cfg = tomllib.loads(read(folder / "book.toml"))
    outs, chapters, files = cfg["output"], [], []
    translated_through = cfg["source"].get("translated_through")
    for fi, o in enumerate(outs):
        o["sections"], ks, o["editions"] = [], [], {}
        o["lines"] = json.loads(read(folder / "lines" / (Path(o["file"]).stem + ".json")))
        for name in o["chapters"]:
            path = folder / "chapters" / name
            try:
                meta, body = front_matter(path)
                k = len(chapters)
                body = notation.modernize(body, o["lines"])
                rows = render(body, str(meta["page"]) if cfg["page_attrs"] else None, folder)
                # 영어 원문만 실은 발췌본은 본문 자체가 원문이다.
                if translated_through == 0 and cfg["source"].get("language") == "en":
                    edition = {"title": meta["title"], "html": ""}
                else:
                    edition = source_edition(folder, name, cfg, rows, body, o["lines"])
                if edition:
                    edition["translated"] = translated_through is None or meta["page"] <= translated_through
                    o["editions"][k] = edition
            except (SourceError, OSError, KeyError, ValueError) as e:
                raise SourceError(f"{path.relative_to(ROOT)}: {e}") from None
            ks.append(k)
            chapters.append({"t": meta["title"], "p": meta["page"]})
            o["sections"].append("\n".join(
                [f'<section class="ch" id="ch{k}" data-k="{k}" data-p0="{meta["page"]}">', *rows,
                 source_line(cfg, meta, rows), '<nav class="chnav" aria-label="장 이동"></nav>', "</section>"]))
        o["body"] = "\n".join(o["sections"])
        files.append({"f": o["file"], "k": ks, "p0": o["first_page"], "p1": o["last_page"]})

    where, errors = {}, []
    for fi, o in enumerate(outs):
        for x in re.findall(r'\bid="([^"]+)"', o["body"]):
            if x in where:
                errors.append(f"id 중복: {x}")
            where[x] = fi
    refs, cross = set(), set()  # cross: 다른 파일에 있는 대상을 가리키는 링크
    for fi, o in enumerate(outs):
        own = set(re.findall(r'href="#([^"]+)"', o["body"]))
        refs |= own
        cross |= {r for r in own if where.get(r, fi) != fi}
        all_text = o["body"] + "".join(e["html"] for e in o["editions"].values())
        for l, i in re.findall(r'data-l="(\d+)" data-i="(\d+)"', all_text):
            if l not in o["lines"] or int(i) > len(o["lines"][l]["m"]):
                errors.append(f'{o["file"]}: 기보 {l}.{i} 가 lines 에 없습니다')
    errors += [f"연결 대상이 없습니다: #{r}" for r in sorted(refs - where.keys())]
    outline = json.loads(read(folder / "outline.json"))
    for e in outline:
        e["f"] = where.get(e["h"], 0)
        if m := re.fullmatch(r"g(\d+\w?)|intro([IVX]+)", e["h"]):
            e["d"] = m[1] or m[2]  # 도해는 목차에서 번호로 묶어 보여 준다
        if e["h"] not in where:
            print(f'주의: {folder.name}/outline.json 의 "{e["t"]}" 이 가리키는 id 가 본문에 없습니다: {e["h"]}', file=sys.stderr)
    if errors:
        raise SourceError(f"{folder.name}:\n  " + "\n  ".join(errors))

    xref = {r: where[r] for r in sorted(cross, key=lambda r: (r[0], len(r), r))}
    dump = lambda d: json.dumps(d, ensure_ascii=False)
    extra = folder / "extra.css"
    css = re.sub(r"/\* @book-css.*?\*/\n", lambda _: read(extra) if extra.exists() else "", read(VIEWER / "theme.css") + read(VIEWER / "style.css"))
    result = {}
    for fi, o in enumerate(outs):
        meta = {"title": cfg["title"], "np": cfg["pages"], "key": cfg["key"], "files": files, "me": fi, "xref": xref}
        meta["translatedThrough"] = translated_through
        meta["tocLevel"] = cfg.get("toc_level", 0)
        meta["sourceLanguage"] = cfg["source"].get("language")
        esc = lambda s: html.escape(str(s))
        values = {
            "page_title": esc(o["title"]), "title": esc(cfg["title"]), "description": esc(cfg["description"]),
            "url": cfg["site"] + "pages/" + o["file"], "og_image": cfg["site"] + "assets/" + cfg["og_image"], "og_alt": esc(cfg["og_alt"]),
            "pages": str(cfg["pages"]), "css": css, "pieces": read(VIEWER / "pieces.svg"),
            "favicon": data_uri(VIEWER / "favicon-32.png"), "touch_icon": data_uri(VIEWER / "apple-touch-icon.png"),
            "editions": dump(o["editions"]).replace("<", "\\u003c"),
            "body": o["body"], "bookmeta": dump(meta), "outline": dump(outline), "chapters": dump(chapters),
            "lines": json.dumps(o["lines"], ensure_ascii=False, separators=(",", ":")), "js": read(VIEWER / "viewer.js"), "theme_js": read(VIEWER / "theme.js"),
        }
        result[o["file"]] = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], read(VIEWER / "template.html"))
    return result


def main():
    check, stale = "--check" in sys.argv[1:], []
    try:
        built = {}
        for toml in sorted((ROOT / "books").glob("*/book.toml")):
            built |= build_book(toml.parent) | about_page(toml.parent, tomllib.loads(read(toml)))
    except SourceError as e:
        sys.exit(f"오류: {e}")
    for name, text in built.items():
        data = text.replace("\n", "\r\n").encode("utf-8")  # 기존 파일과 같은 CRLF 줄바꿈
        path = ROOT / "pages" / name
        same = path.exists() and path.read_bytes() == data
        if check:
            stale += [] if same else [name]
        elif not same:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        print(f"{'같음' if same else '다름' if check else '생성'}  {name}  {len(data):,} bytes")
    if stale:
        sys.exit("원고와 HTML이 다릅니다. python build.py 를 실행하세요.")


if __name__ == "__main__":
    main()
