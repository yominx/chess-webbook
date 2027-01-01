"""Connect printed English moves to the same replay positions as the translation."""
import re
import html
from difflib import SequenceMatcher
import hashlib
import json

LINK = re.compile(r'\[([^\[\]]+)\]\(m:(\d+)\.(\d+)( pl)?\)')
PIECE = r'(?:[KQ] *)?(?:Kt|[KQRBP])(?: *P)?'
OLD = re.compile(
    rf"(?<![a-zA-Z])(?:[O0](?: *[-—] *[O0]){{1,2}}|"
    rf"(?P<piece>{PIECE})(?: *\([KQRBPt 1-8]+\))? *"
    rf"(?:[—–-] *(?P<file>(?:[KQ] *)?(?:Kt|[KQRB]))(?: *(?P<rank>[1-8]))?"
    rf"|[×xX] *(?P<victim>{PIECE})))"
    r"(?: *(?:dis\.? *|dbl\.? *)?ch(?![a-z]))?(?![a-zA-Z0-9])")


def san(m, lines):
    return lines[m[2]]['s'][int(m[3])-1]


MOVE_LABEL = re.compile(
    r'(\d*\.{1,3}\s*)?(?:O-O(?:-O)?|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?)[+#]?([!?]*)')


def modernize(text, lines):
    """표시되는 수만 재생용 SAN과 통일한다. 수 번호, 평가 기호와 설명 문구는 보존한다."""
    def replace(m):
        if not int(m[3]) or re.fullmatch(r"[a-h][1-8]", m[1]):
            return m[0]
        label = m[1]
        move = MOVE_LABEL.fullmatch(label)
        if move:
            prefix, marks = move.groups('')
        elif OLD.fullmatch(label.rstrip('!?')):
            prefix, marks = '', label[len(label.rstrip('!?')):]
        else:
            return m[0]
        return '[' + prefix + san(m, lines) + marks + m[0][m.end(1)-m.start():]
    return LINK.sub(replace, text)


def annotate(source, folder, lines, name):
    """Read the reviewed sequence of move references and prose-only SAN labels.

    A changed sequence must not silently shift all following replay positions.
    """
    table = json.loads((folder / 'notation.json').read_text(encoding='utf-8')).get(name)
    if not table:
        return source
    if 'san_spans' in table:
        # Reviewed English text with modern notation. Never attach a replay to
        # a different word after editing the manuscript.
        parts, end = [], 0
        for offset, label, key, ply in table['san_spans']:
            line = lines[str(key)]
            if (offset < end or not source.startswith(label, offset)
                    or not 1 <= ply <= len(line['s'])
                    or re.sub(r'^\d+\.+', '', label) != line['s'][ply - 1]):
                raise ValueError(f'{name}: SAN 연결 확인 필요 ({key}.{ply})')
            parts.extend([source[end:offset], f'[{label}](m:{key}.{ply})'])
            end = offset + len(label)
        return ''.join(parts) + source[end:]
    source = source.replace('R B 7 ch', 'R - B 7 ch').replace('P K 4 !', 'P - K 4 !')
    source = source.replace('Kt—QB8, but', 'Kt—QB3, but')
    tokens = [m[0] for m in OLD.finditer(source)]
    digest = hashlib.sha256('|'.join(tokens).encode()).hexdigest()
    if digest != table['check'] or len(tokens) != len(table['moves']):
        raise ValueError(f'{name}: 원문 기보와 notation.json 대조 필요')
    values = iter(table['moves'])

    def render_move(_):
        value = next(values)
        if not re.fullmatch(r'\d+\.\d+', value):
            return value.replace('_', ' ')
        key, index = value.split('.')
        label = lines[key]['s'][int(index)-1]
        return f'[{label}](m:{value})'

    text = OLD.sub(render_move, source)
    # Moves written out in prose, or omitted by the printer.
    if name == '10-game-04.md':
        text = text.replace("Black Castles on the Queen's side", "Black castles queenside [O-O-O](m:370.24)")
        text = text.replace("Black Castles on the King's side", "Black castles kingside [O-O](m:373.1)")
    elif name == '03-half-open-games.md':
        text = text.replace('by capturing K6', 'by playing [dxe6](m:12.2)')
    elif name == '04-closed-openings.md':
        text = text.replace('9. | [Qe2](m:81.17) | ———', '9. | [Qe2](m:81.17) | [O-O](m:81.18)')
    elif name == '05-combination.md':
        text = text.replace('Knight is captured Queen recaptures', 'the knight is captured ([Qxe7](m:2002.1)), the queen recaptures ([Qxe7](m:2002.2))')
        text = text.replace('3. | K moves |', '3. | K moves (e.g. [Kf3](m:101.4)) |')
    return text

PAGE = re.compile(r'\[\[p(?:age )?(\d+)\]\]')
OCR_MOVE = re.compile(OLD.pattern.replace('(?P<rank>[1-8])', r'(?P<rank>[1-8]|sq)'))


def piece(token):
    return token.replace(' ', '').replace('Kt', 'N')[-1]


def printed_key(m):
    if not m['piece']:
        return m[0].count('—') + m[0].count('-')
    if m['victim']:
        return piece(m['piece']) + 'x'
    rank = m['rank']
    return piece(m['piece']) + piece(m['file']) + ('1' if rank in (None, 'sq') else rank)


def replay_key(m, lines):
    line, i = lines[m[2]], int(m[3])-1
    if i < 0 or line['m'][i] == '0000':
        return None
    label = line['s'][i]
    if label.startswith('O-O'):
        return label.count('-')
    moving = label[0] if label[0] in 'KQRBN' else 'P'
    if 'x' in label:
        return moving + 'x'
    uci = line['m'][i]
    file = 'RNBQKBNR'[ord(uci[2])-97]
    rank = int(uci[3])
    return moving + file + str(9-rank if (line['n']+i)%2 else rank)


def paged_matches(text, pattern, first):
    pages = {}
    marks = iter(PAGE.finditer(text))
    mark = next(marks, None)
    page = first
    for m in pattern.finditer(text):
        while mark and mark.start() < m.start():
            page = int(mark[1])
            mark = next(marks, None)
        pages.setdefault(page, []).append(m)
    return pages


def ocr_moves(source, translated, lines, first, english):
    """교정 전 OCR에서 같은 쪽에 연속으로 일치하는 수만 연결한다."""
    refs = paged_matches(translated, LINK, first)
    tokens = paged_matches(source, OCR_MOVE, first) if english else {}
    replacements = {}
    for page, moves in refs.items():
        printed = tokens.get(page, [])
        a = [printed_key(m) for m in printed]
        b = [replay_key(m, lines) for m in moves]
        for i, j, size in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
            if size < 3 or not any(key and not str(key).endswith('x') for key in a[i:i+size]):
                continue
            for token, ref in zip(printed[i:i+size], moves[j:j+size]):
                file = (token['file'] or '').replace(' ', '').replace('Kt', 'N')
                uci = lines[ref[2]]['m'][int(ref[3])-1]
                if len(file) == 2 and (file[0] == 'Q') != (uci[2] < 'e'):
                    continue
                replacements[token.start()] = f'[{san(ref, lines)}](m:{ref[2]}.{ref[3]})'
    return OCR_MOVE.sub(lambda m: replacements.get(m.start(), m[0]), source) if replacements else source


REPLAY = re.compile(r'<a class="mv" data-l="(\d+)" data-i="(\d+)"')
MARK = re.compile(r'class="pg" id="p(\d+)"')


def include_replays(source, rows, lines, first):
    """Provide every remaining variation on its printed page without guessing OCR positions."""
    available = set(REPLAY.findall(''.join(source)))
    if not available and not any('class="mv"' in row for row in rows):
        return source
    extras = {}
    page = first
    for row in rows:
        for match in re.finditer(f'{MARK.pattern}|{REPLAY.pattern}', row):
            if match[1]:
                page = int(match[1])
                continue
            key, index = match[2], match[3]
            if (key,index) in available:
                continue
            available.add((key,index))
            extras.setdefault(page, []).append((key,int(index)))
    if not extras:
        return source
    starts = {first: 0}
    for i,row in enumerate(source):
        for p in MARK.findall(row):
            starts[int(p)] = i
    for p,moves in sorted(extras.items(), reverse=True):
        group = []
        prev = None
        for key,index in moves:
            line = lines[key]
            ply = line['n'] + index-1
            prefix = str(ply//2+1) + ('...' if ply%2 else '.')
            if prev != (key,index-1) and group:
                group.append(' · ')
            label = prefix + line['s'][index-1] if index else '◇'
            group.append(f'<a class="mv" data-l="{key}" data-i="{index}">{html.escape(label)}</a>')
            prev = (key,index)
        at = next((starts[n] for n in sorted(starts) if n>p), len(source))
        source.insert(at, f'<div class="san"><b>p. {p} · SAN</b> ' + ' '.join(group) + '</div>')
    return source
