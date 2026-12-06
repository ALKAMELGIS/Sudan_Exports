"""Replace §VEC:name§ placeholders with native, editable Word drawings.

Each SVG in build/<name>.svg (the maps from maps.mjs and the pipeline diagram) is converted into one
DrawingML group (wpg:wgp): every country, flow, route, box and swatch becomes a freeform shape
(wps:wsp with a:custGeom) and every label becomes a text box, so the figure can be edited in Word:
recolour a country, move or retype a label, change a line.
"""
import os, re, sys, zipfile, math
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
SVGDIR = os.environ.get('SVG_DIR', f'{ROOT}/paper/figures')
DOCX = f"{ROOT}/paper/{os.environ.get('DOCX_NAME', 'Sudan exports 2003-2026 paper.docx')}"
TEXT_W_IN = 6.27                     # A4 minus 1-inch margins
EMU_IN = 914400
SANS = 'Arial'
NS = '{http://www.w3.org/2000/svg}'
LANG = os.environ.get('SHAPES_LANG', 'en')
if LANG == 'ar':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from shapes_ar import ar as translate
else:
    translate = lambda t: t

def parse_css(svg):
    st = svg.find(f'{NS}style')
    rules = {}
    if st is None or not st.text: return rules
    for sel, body in re.findall(r'([^{}]+)\{([^}]*)\}', st.text):
        props = dict((k.strip(), v.strip()) for k, v in (p.split(':', 1) for p in body.split(';') if ':' in p))
        for s in sel.split(','):
            rules[s.strip()] = props
    return rules

def style_of(el, css, tag):
    s = {}
    s.update(css.get(tag, {}))
    for c in (el.get('class') or '').split():
        s.update(css.get('.' + c, {}))
    for k in ['fill', 'stroke', 'stroke-width', 'stroke-opacity', 'fill-opacity', 'opacity', 'font-size', 'font-weight',
              'text-anchor', 'dominant-baseline', 'stroke-dasharray', 'marker-end', 'letter-spacing']:
        if el.get(k) is not None: s[k] = el.get(k)
    if el.get('style'):
        for p in el.get('style').split(';'):
            if ':' in p: k, v = p.split(':', 1); s[k.strip()] = v.strip()
    return s

def px(v, default=0.0):
    if v is None: return default
    m = re.match(r'-?[\d.]+', str(v)); return float(m.group()) if m else default

def hexcol(c):
    c = (c or '').strip()
    if c.startswith('#'):
        c = c[1:]
        if len(c) == 3: c = ''.join(ch * 2 for ch in c)
        return c.upper()
    named = {'white': 'FFFFFF', 'black': '000000'}
    return named.get(c, None)

def tokenize_path(d):
    for cmd, args in re.findall(r'([MLQHVZCmlqhvzc])([^MLQHVZCmlqhvzc]*)', d):
        nums = [float(x) for x in re.findall(r'-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?', args)]
        yield cmd, nums

class Conv:
    def __init__(self, svg_path):
        self.tree = ET.parse(svg_path); self.svg = self.tree.getroot()
        vb = [float(x) for x in self.svg.get('viewBox').split()]
        self.W, self.H = vb[2], vb[3]
        self.css = parse_css(self.svg)
        self.s = TEXT_W_IN * EMU_IN / self.W          # EMU per SVG unit
        self.pt = TEXT_W_IN * 72 / self.W             # points per SVG unit
        self.patterns = {}
        for p in self.svg.iter(f'{NS}pattern'):
            rect = p.find(f'{NS}rect'); fg = '16212B'
            for ch in p:
                if ch.tag in (f'{NS}path', f'{NS}line') and ch.get('stroke'): fg = hexcol(ch.get('stroke')) or fg
            self.patterns[p.get('id')] = (fg, hexcol(rect.get('fill')) if rect is not None else 'FFFFFF')
        self.markers = {m.get('id') for m in self.svg.iter(f'{NS}marker')}
        self.shapes = []; self.nid = 2
        # boxes, so right-to-left labels can be right-aligned inside the box that holds them
        self.boxes = [tuple(px(r.get(k)) for k in ('x', 'y', 'width', 'height')) for r in self.svg.iter(f'{NS}rect') if px(r.get('width')) < self.W - 1]

    def E(self, v): return int(round(v * self.s))

    # ---- fills and lines
    def fill_xml(self, st):
        f = st.get('fill', 'black')
        if f in ('none', 'transparent'): return '<a:noFill/>'
        m = re.match(r'url\(#([^)]+)\)', f)
        if m and m.group(1) in self.patterns:
            fg, bg = self.patterns[m.group(1)]
            return f'<a:pattFill prst="wdUpDiag"><a:fgClr><a:srgbClr val="{fg}"/></a:fgClr><a:bgClr><a:srgbClr val="{bg}"/></a:bgClr></a:pattFill>'
        c = hexcol(f) or '000000'
        a = px(st.get('fill-opacity', st.get('opacity')), 1.0)
        alpha = f'<a:alpha val="{int(a * 100000)}"/>' if a < 1 else ''
        return f'<a:solidFill><a:srgbClr val="{c}">{alpha}</a:srgbClr></a:solidFill>'

    def ln_xml(self, st, arrow=False):
        s = st.get('stroke')
        if not s or s == 'none': return '<a:ln><a:noFill/></a:ln>'
        w = max(3175, int(px(st.get('stroke-width'), 1.0) * self.s))
        a = px(st.get('stroke-opacity', st.get('opacity')), 1.0)
        alpha = f'<a:alpha val="{int(a * 100000)}"/>' if a < 1 else ''
        dash = '<a:prstDash val="dash"/>' if st.get('stroke-dasharray') else ''
        tail = '<a:tailEnd type="triangle" w="med" len="med"/>' if arrow else ''
        return f'<a:ln w="{w}" cap="rnd"><a:solidFill><a:srgbClr val="{hexcol(s) or "000000"}">{alpha}</a:srgbClr></a:solidFill>{dash}<a:round/>{tail}</a:ln>'

    # ---- geometry
    def geom_from_path(self, d):
        """SVG path (M L Q H V Z, absolute) -> list of subpaths of ('M'|'L'|'Q'|'Z', points)."""
        segs = []; cur = (0, 0); start = (0, 0); last_kept = None
        for cmd, n in tokenize_path(d):
            if cmd == 'M':
                for i in range(0, len(n), 2):
                    p = (n[i], n[i + 1])
                    if i == 0: segs.append(('M', [p])); start = p
                    else: segs.append(('L', [p]))
                    cur = last_kept = p
            elif cmd == 'L':
                for i in range(0, len(n), 2):
                    p = (n[i], n[i + 1]); cur = p
                    if last_kept and abs(p[0] - last_kept[0]) + abs(p[1] - last_kept[1]) < 0.9: continue   # drop sub-pixel steps
                    segs.append(('L', [p])); last_kept = p
            elif cmd == 'H':
                for x in n: cur = (x, cur[1]); segs.append(('L', [cur])); last_kept = cur
            elif cmd == 'V':
                for y in n: cur = (cur[0], y); segs.append(('L', [cur])); last_kept = cur
            elif cmd == 'Q':
                for i in range(0, len(n), 4):
                    c1, p = (n[i], n[i + 1]), (n[i + 2], n[i + 3]); segs.append(('Q', [c1, p])); cur = last_kept = p
            elif cmd == 'C':
                for i in range(0, len(n), 6):
                    pts = [(n[i], n[i + 1]), (n[i + 2], n[i + 3]), (n[i + 4], n[i + 5])]; segs.append(('C', pts)); cur = last_kept = pts[-1]
            elif cmd in 'Zz':
                segs.append(('Z', [])); cur = start
            else:
                raise ValueError('unsupported path command ' + cmd)
        return segs

    def add_geom(self, segs, st, arrow=False, name='Shape'):
        pts = [p for _, ps in segs for p in ps]
        if not pts: return
        x0 = min(p[0] for p in pts); y0 = min(p[1] for p in pts)
        x1 = max(p[0] for p in pts); y1 = max(p[1] for p in pts)
        w, h = max(x1 - x0, 0.01), max(y1 - y0, 0.01)
        W, H = max(self.E(w), 1), max(self.E(h), 1)
        P = lambda p: f'<a:pt x="{self.E(p[0] - x0)}" y="{self.E(p[1] - y0)}"/>'
        body = []
        for k, ps in segs:
            if k == 'M': body.append(f'<a:moveTo>{P(ps[0])}</a:moveTo>')
            elif k == 'L': body.append(f'<a:lnTo>{P(ps[0])}</a:lnTo>')
            elif k == 'Q': body.append(f'<a:quadBezTo>{P(ps[0])}{P(ps[1])}</a:quadBezTo>')
            elif k == 'C': body.append(f'<a:cubicBezTo>{"".join(P(p) for p in ps)}</a:cubicBezTo>')
            elif k == 'Z': body.append('<a:close/>')
        filled = st.get('fill', 'black') not in ('none', 'transparent')
        geom = (f'<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/><a:pathLst>'
                f'<a:path w="{W}" h="{H}"{"" if filled else " fill=\"none\""}>{"".join(body)}</a:path></a:pathLst></a:custGeom>')
        self.shape(x0, y0, w, h, geom, self.fill_xml(st), self.ln_xml(st, arrow), name)

    def shape(self, x, y, w, h, geom, fill, ln, name):
        i = self.nid; self.nid += 1
        self.shapes.append(
            f'<wps:wsp><wps:cNvPr id="{i}" name="{escape(name)} {i}"/><wps:cNvSpPr/>'
            f'<wps:spPr><a:xfrm><a:off x="{self.E(x)}" y="{self.E(y)}"/><a:ext cx="{max(self.E(w), 1)}" cy="{max(self.E(h), 1)}"/></a:xfrm>'
            f'{geom}{fill}{ln}</wps:spPr><wps:bodyPr/></wps:wsp>')

    def rect(self, el, st):
        x, y, w, h = (px(el.get(k)) for k in ('x', 'y', 'width', 'height'))
        if w >= self.W - 1 and h >= self.H - 1 and x == 0 and y == 0 and hexcol(st.get('fill')) in ('FFFFFF', None):
            return                                   # page background: Word's page is already white
        y1 = min(y + h, self.H); h = y1 - y          # the legend band rect runs past the canvas
        rx = px(el.get('rx'))
        geom = '<a:prstGeom prst="roundRect"><a:avLst/></a:prstGeom>' if rx else '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        self.shape(x, y, w, h, geom, self.fill_xml(st), self.ln_xml(st), 'Box')

    def circle(self, el, st):
        cx, cy, r = px(el.get('cx')), px(el.get('cy')), px(el.get('r'))
        self.shape(cx - r, cy - r, 2 * r, 2 * r, '<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>', self.fill_xml(st), self.ln_xml(st), 'Point')

    def line(self, el, st):
        x1, y1, x2, y2 = (px(el.get(k)) for k in ('x1', 'y1', 'x2', 'y2'))
        self.add_geom([('M', [(x1, y1)]), ('L', [(x2, y2)])], dict(st, fill='none'), name='Line')

    def text(self, el, st):
        t = translate(''.join(el.itertext()).strip())
        if not t: return
        rtl = bool(re.search(r'[\u0600-\u06FF]', t))
        fs = px(st.get('font-size'), 16)
        bold = str(st.get('font-weight', '400')) in ('700', 'bold', '600')
        col = hexcol(st.get('fill')) or '16212B'
        x, y = px(el.get('x')), px(el.get('y'))
        anchor = st.get('text-anchor', 'start')
        w = len(t) * fs * (0.60 if bold else 0.55) + fs * 0.8
        if rtl and anchor == 'start':
            inside = [b for b in self.boxes if b[0] <= x <= b[0] + b[2] and b[1] <= y <= b[1] + b[3]]
            if inside:
                bx, by, bw, bh = min(inside, key=lambda b: b[2] * b[3])
                pad = x - bx; room = bw - 2 * pad
                if w > room: fs *= max(0.62, room / w); w = room
                x = bx + bw - pad; anchor = 'end'
        h = fs * 1.35
        if st.get('dominant-baseline') in ('central', 'middle'): top = y - h / 2
        else: top = y - fs * 1.02
        left = x if anchor == 'start' else (x - w / 2 if anchor == 'middle' else x - w)
        jc = {'start': 'left', 'middle': 'center', 'end': 'right'}[anchor]
        halo = st.get('paint-order') == 'stroke' and st.get('stroke') not in (None, 'none')
        glow = ('<w14:glow w14:rad="38100"><w14:srgbClr w14:val="FFFFFF"><w14:alpha w14:val="10000"/></w14:srgbClr></w14:glow>' if halo else '')
        size = max(8, int(round(fs * self.pt * 2)))      # half-points
        rpr = (f'<w:rPr><w:rFonts w:ascii="{SANS}" w:hAnsi="{SANS}" w:cs="{SANS}"/>{"<w:b/><w:bCs/>" if bold else ""}'
               f'<w:color w:val="{col}"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/>{"<w:rtl/>" if rtl else ""}{glow}</w:rPr>')
        i = self.nid; self.nid += 1
        self.shapes.append(
            f'<wps:wsp><wps:cNvPr id="{i}" name="Label {i}"/><wps:cNvSpPr txBox="1"/>'
            f'<wps:spPr><a:xfrm><a:off x="{self.E(left)}" y="{self.E(top)}"/><a:ext cx="{self.E(w)}" cy="{self.E(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></wps:spPr>'
            f'<wps:txbx><w:txbxContent><w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:jc w:val="{jc}"/>'
            f'<w:rPr><w:sz w:val="{size}"/></w:rPr></w:pPr><w:r>{rpr}<w:t xml:space="preserve">{escape(t)}</w:t></w:r></w:p></w:txbxContent></wps:txbx>'
            f'<wps:bodyPr rot="0" vert="horz" wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr" anchorCtr="0"><a:noAutofit/></wps:bodyPr></wps:wsp>')

    def walk(self, node, inherited):
        for el in node:
            tag = el.tag.replace(NS, '')
            if tag in ('defs', 'style', 'marker', 'pattern', 'title', 'desc'): continue
            st = dict(inherited); st.update(style_of(el, self.css, tag))
            if tag == 'g': self.walk(el, st)
            elif tag == 'path':
                m = re.match(r'url\(#([^)]+)\)', st.get('marker-end', ''))
                self.add_geom(self.geom_from_path(el.get('d')), st, arrow=bool(m and m.group(1) in self.markers), name='Area' if st.get('fill', 'black') != 'none' else 'Line')
            elif tag == 'rect': self.rect(el, st)
            elif tag == 'circle': self.circle(el, st)
            elif tag == 'line': self.line(el, st)
            elif tag == 'text': self.text(el, st)

    def drawing(self, n, title):
        text_css = self.css.get('text', {})
        self.walk(self.svg, {})
        cx, cy = self.E(self.W), self.E(self.H)
        grp = (f'<wpg:wgp><wpg:cNvGrpSpPr/><wpg:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/>'
               f'<a:chOff x="0" y="0"/><a:chExt cx="{cx}" cy="{cy}"/></a:xfrm></wpg:grpSpPr>{"".join(self.shapes)}</wpg:wgp>')
        return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
                f'<wp:docPr id="{6000 + n}" name="Figure {escape(title)}"/><wp:cNvGraphicFramePr/>'
                f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup">'
                f'{grp}</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'), len(self.shapes)

if __name__ == '__main__':
    zin = zipfile.ZipFile(DOCX); files = {n: zin.read(n) for n in zin.namelist()}; zin.close()
    doc = files['word/document.xml'].decode('utf8')
    n = 0
    for key in re.findall(r'§VEC:([a-z_0-9]+)§', doc):
        n += 1
        drawing, k = Conv(f'{SVGDIR}/{key}.svg').drawing(n, key)
        doc, c = re.subn(r'<w:r>(?:(?!</w:r>).)*?§VEC:' + key + r'§(?:(?!</w:r>).)*?</w:r>', lambda m: drawing, doc, count=1, flags=re.S)
        assert c == 1, key
        print(f'  {key}: {k} shapes')
    files['word/document.xml'] = doc.encode('utf8')
    with zipfile.ZipFile(DOCX, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in ['[Content_Types].xml'] + [f for f in files if f != '[Content_Types].xml']: z.writestr(f, files[f])
    print('native drawings:', n)
