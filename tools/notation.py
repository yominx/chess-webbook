"""Connect printed English moves to the same replay positions as the translation."""
import re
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


def modernize(text, lines):
    """Keep supplied move numbers, annotation marks and line indices."""
    def replace(m):
        label = m[1]
        if not OLD.search(label):
            return m[0]
        return '[' + san(m, lines) + label[len(label.rstrip('!?')):] + m[0][m.end(1)-m.start():]
    return LINK.sub(replace, text)


def annotate(source, folder, lines, name):
    """Read the reviewed sequence of move references and prose-only SAN labels.

    A changed sequence must not silently shift all following replay positions.
    """
    table = json.loads((folder / 'notation.json').read_text(encoding='utf-8')).get(name)
    if not table:
        return source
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
