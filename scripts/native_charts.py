"""Replace chart placeholders in the paper DOCX with native, editable Word charts.

Each chart is a DrawingML chart part (word/charts/chartN.xml) with its data in an
embedded Excel workbook, so it can be restyled and its data edited in Word.
"""
import io, json, os, re, sys, zipfile
from xml.sax.saxutils import escape
import numpy as np, pandas as pd
from openpyxl import Workbook

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
DOCX = f"{ROOT}/paper/{os.environ.get('DOCX_NAME', 'Sudan exports 2003-2026 paper.docx')}"
DATA = sys.argv[2] if len(sys.argv) > 2 else 'web/data.json'
TAB = f'{ROOT}/data/csv/' if len(sys.argv) <= 3 else sys.argv[3]
EMU = 914400
FONT = 'Arial'

D = json.load(open(DATA)); Y = D['years']
SH = {'ARE': 'UAE', 'USA': 'United States', 'GBR': 'United Kingdom', 'KOR': 'South Korea', 'CHN': 'China', 'TUR': 'Türkiye', 'SAU': 'Saudi Arabia'}
nm = lambda i: SH.get(i, D['names'].get(i, [i, i])[1])
A = pd.read_csv(TAB + 'annual.csv')

# ------------------------------------------------------------------ specs
def era_col(y): return '3A434B' if y <= 2011 else ('C9A227' if y <= 2022 else 'B63A2F')
specs = {}
yrs = [str(y) for y in A.year]
pet = (A.petroleum.fillna(0) / 1e6).round(3).tolist(); non = ((A.total - A.petroleum.fillna(0)) / 1e6).round(3).tolist()
partial = [i for i, p in enumerate(A.period) if p != 'Jan-Dec']
specs['totals'] = dict(type='bar', grouping='stacked', cats=yrs, w=6.3, h=3.0, legend='t', gap=35,
    y=dict(title='US$ billion', min=0, max=12, major=2, fmt='0'), x=dict(rot=-5400000),
    series=[dict(name='Petroleum', values=pet, color='1F2428', patt={i: '1F2428' for i in partial}),
            dict(name='Non-petroleum', values=non, color='D4A20F', patt={i: 'D4A20F' for i in partial})])

GR = {'Crude oil and products': ['crude_oil', 'petroleum_products', 'petroleum', 'kerosene', 'fuel_oil'], 'Gold': ['gold'], 'Livestock, meat, hides': ['livestock', 'meat', 'hides_skins'],
      'Sesame': ['sesame'], 'Groundnuts': ['groundnuts'], 'Gum arabic': ['gum_arabic'], 'Cotton': ['cotton']}
GC = {'Crude oil and products': '1F2428', 'Gold': 'D4A20F', 'Livestock, meat, hides': '2F7D4F', 'Sesame': 'F28C28', 'Groundnuts': '7B4A2A', 'Gum arabic': 'B5651D', 'Cotton': '4A90C2', 'Other': 'C3C9CF'}
comp = {k: [] for k in list(GR) + ['Other']}
for y in Y:
    g = y['commodities']; t = y['total']; s = 0
    for k, ks in GR.items():
        v = sum(g.get(z, 0) for z in ks) / t * 100; comp[k].append(round(v, 2)); s += v
    comp['Other'].append(round(max(0, 100 - s), 2))
specs['composition'] = dict(type='area', grouping='percentStacked', cats=[str(y['year']) for y in Y], w=6.3, h=3.1, legend='r',
    y=dict(title='Share of exports (%)', min=0, max=1, major=0.2, fmt='0%'), x=dict(rot=-5400000),
    series=[dict(name=k, values=v, color=GC[k]) for k, v in comp.items()])

specs['concentration'] = dict(type='line', cats=yrs, w=6.3, h=3.0, legend='t',
    y=dict(title='Herfindahl–Hirschman index', min=0, max=0.9, major=0.1, fmt='0.0'), x=dict(rot=-5400000),
    series=[dict(name='Destinations (HHI)', values=A.hhi_dest.round(3).tolist(), color='0F4C81', marker='circle', width=2.0),
            dict(name='Goods (HHI)', values=A.hhi_goods.round(3).tolist(), color='B63A2F', marker='square', width=2.0),
            dict(name='0.25: highly concentrated', values=[0.25] * len(yrs), color='B65F5F', dash='dash', width=0.9),
            dict(name='0.15: moderately concentrated', values=[0.15] * len(yrs), color='C9A227', dash='dash', width=0.9)])

B = pd.read_csv(TAB + 'chow.csv'); by = sorted(B.break_year.unique())
lab = {'log total exports': 'Log total exports', 'petroleum share': 'Petroleum share', 'HHI destinations': 'HHI, destinations'}
cl = {'log total exports': '16212B', 'petroleum share': 'B63A2F', 'HHI destinations': '0F4C81'}
mk = {'log total exports': 'circle', 'petroleum share': 'square', 'HHI destinations': 'triangle'}
specs['breaks'] = dict(type='line', cats=[str(b) for b in by], w=6.3, h=3.0, legend='t',
    y=dict(title='Chow F statistic', min=0, max=25, major=5, fmt='0'), x=dict(title='Candidate break year'),
    series=[dict(name=lab[s], values=[round(float(B[(B.series == s) & (B.break_year == b)].F.iloc[0]), 2) for b in by], color=cl[s], marker=mk[s], width=1.6) for s in lab] +
           [dict(name='Andrews (1993) 5% critical value', values=[11.79] * len(by), color='53606B', dash='dash', width=1.0)])

S = pd.read_csv(TAB + 'spearman.csv')
specs['rank'] = dict(type='combo', cats=[f"{str(a)[2:]}–{str(b)[2:]}" for a, b in zip(S.y0, S.y1)], w=6.3, h=2.9, legend='t',
    y=dict(title='Spearman ρ, year to year', min=0, max=1, major=0.2, fmt='0.0'), y2=dict(title='Top-10 buyers kept', min=0, max=10, major=2, fmt='0'), x=dict(rot=-5400000),
    series=[dict(name='Spearman ρ', values=S.rho.round(3).tolist(), color='3A434B', kind='bar', pts={i: era_col(a) for i, a in enumerate(S.y0)}),
            dict(name='Top-10 buyers kept (right axis)', values=S.top10_overlap.tolist(), color='0F4C81', kind='line', marker='circle', noline=True, secondary=True)])

specs['reconcile'] = dict(type='line', cats=yrs, w=6.3, h=2.5, legend='t',
    y=dict(title='% of printed total', min=94, max=104, major=2, fmt='0'), x=dict(rot=-5400000),
    series=[dict(name='Goods ÷ printed total', values=(A.goods_sum_ratio * 100).round(2).tolist(), color='D4A20F', marker='circle', noline=True),
            dict(name='Buyers + “other countries” ÷ printed total', values=(A.ctry_sum_ratio * 100).round(2).tolist(), color='0F4C81', marker='square', noline=True)])

Q = pd.read_csv(TAB + 'quarters.csv')
qy = sorted(Q.year.unique())
specs['quarters_a'] = dict(type='line', cats=[str(y) for y in qy], w=3.55, h=2.7, legend='t',
    y=dict(title='US$ billion', min=0, max=3.5, major=0.5, fmt='0.0'), x=dict(rot=-5400000),
    series=[dict(name=q, values=[round(float(Q[(Q.year == y) & (Q.q == q)].v.iloc[0]) / 1e6, 3) for y in qy], color=c, marker='circle', width=1.4)
            for q, c in zip(['Q1', 'Q2', 'Q3', 'Q4'], ['0F4C81', '6F97C2', 'C9A227', 'B63A2F'])])
eraq = lambda yr: 'Oil era' if yr <= 2011 else ('Gold era' if yr <= 2022 else 'War years')
Q['era'] = Q.year.map(eraq)
Pq = Q.pivot_table(index='q', columns='era', values='share', aggfunc='mean') * 100
specs['quarters_b'] = dict(type='bar', grouping='clustered', cats=['Q1', 'Q2', 'Q3', 'Q4'], w=2.7, h=2.7, legend='t', gap=60,
    y=dict(title='Share of the year (%)', min=15, max=30, major=5, fmt='0'),
    series=[dict(name=e, values=Pq[e].round(2).tolist(), color=c) for e, c in zip(['Oil era', 'Gold era', 'War years'], ['3A434B', 'C9A227', 'B63A2F'])])

G = json.load(open(TAB + 'goods_buyers.json'))
gy = [str(y) for y in range(2004, 2027)]
PAL = ['0F4C81', 'C9A227', '2F7D4F', 'B63A2F']
for gk, title in [('gold', 'Gold'), ('livestock', 'Livestock'), ('sesame', 'Sesame'), ('gum_arabic', 'Gum arabic')]:
    df = pd.DataFrame(G[gk]); top = df.groupby('country').value.sum().sort_values(ascending=False).index[:4].tolist()
    ser = []
    for c, col in zip(top, PAL):
        ser.append(dict(name=c, values=[round(float(df[(df.year == int(y)) & (df.country == c)].share.sum()) * 100, 1) if int(y) in set(df.year) else None for y in gy], color=col))
    ser.append(dict(name='Others', values=[round(float(df[(df.year == int(y)) & (~df.country.isin(top))].share.sum()) * 100, 1) if int(y) in set(df.year) else None for y in gy], color='C3C9CF'))
    specs['goods_' + gk] = dict(type='bar', grouping='stacked', cats=gy, w=3.1, h=2.55, legend='t', gap=25, title=title,
        y=dict(title='Share of the good (%)', min=0, max=100, major=20, fmt='0'), x=dict(rot=-5400000, skip=2), series=ser)


# ------------------------------------------------------------------ pies: three snapshot years
PIE_YEARS = [2008, 2018, 2025]
for yr in PIE_YEARS:
    i = [y['year'] for y in Y].index(yr)
    cats = [k for k in comp if comp[k][i] >= 0.05]
    vals = [round(comp[k][i], 2) for k in cats]
    specs[f'pie_goods_{yr}'] = dict(type='pie', cats=cats, w=2.05, h=2.2, legend='none', title=str(yr), min_label=5,
        series=[dict(name=f'Share of exports, {yr} (%)', values=vals, color='C3C9CF', pts={j: GC[k] for j, k in enumerate(cats)})])
CC = {'CHN': 'B63A2F', 'JPN': '6F97C2', 'ARE': 'C9A227', 'IDN': '8E6FB0', 'SAU': '2F7D4F', 'EGY': '0F4C81', 'OMN': '7B4A2A'}
for yr in PIE_YEARS:
    y = next(z for z in Y if z['year'] == yr); t = y.get('ctotal') or y['total']
    top = sorted(y['countries'].items(), key=lambda kv: -kv[1])[:4]
    cats = [nm(k) for k, _ in top] + ['All others']
    vals = [round(v / t * 100, 2) for _, v in top]; vals.append(round(100 - sum(vals), 2))
    specs[f'pie_buyers_{yr}'] = dict(type='pie', cats=cats, w=2.05, h=2.2, legend='none', title=str(yr), min_label=5,
        series=[dict(name=f'Share of exports, {yr} (%)', values=vals, color='C3C9CF', pts={j: CC.get(k, '9AA4AE') for j, (k, _) in enumerate(top)} | {len(top): 'C3C9CF'})])


PPR = ' rtl="0"' if os.environ.get('CHART_LANG') == 'ar' else ''
# ------------------------------------------------------------------ Arabic labels (CHART_LANG=ar)
if os.environ.get('CHART_LANG') == 'ar':
    AR = {'US$ billion': 'مليار دولار', 'Petroleum': 'بترول', 'Non-petroleum': 'غير بترولي', 'Share of exports (%)': 'حصة الصادرات (%)',
          'Crude oil and products': 'نفط خام ومشتقاته', 'Gold': 'ذهب', 'Livestock, meat, hides': 'ماشية ولحوم وجلود', 'Sesame': 'سمسم',
          'Groundnuts': 'فول سوداني', 'Gum arabic': 'صمغ عربي', 'Cotton': 'قطن', 'Other': 'أخرى', 'Others': 'آخرون', 'Livestock': 'ماشية',
          'Herfindahl–Hirschman index': 'مؤشر هيرفندال–هيرشمان', 'Destinations (HHI)': 'الوجهات (HHI)', 'Goods (HHI)': 'السلع (HHI)',
          '0.25: highly concentrated': '0.25: شديد التركّز', '0.15: moderately concentrated': '0.15: متوسط التركّز',
          'Chow F statistic': 'إحصاءة F لتشاو', 'Candidate break year': 'سنة الانكسار المرشحة', 'Log total exports': 'لوغاريتم إجمالي الصادرات',
          'Petroleum share': 'حصة البترول', 'HHI, destinations': 'HHI الوجهات', 'Andrews (1993) 5% critical value': 'القيمة الحرجة لأندروز (1993) عند 5%',
          'Spearman ρ, year to year': 'ρ سبيرمان من عام إلى آخر', 'Top-10 buyers kept': 'المتبقون من أكبر 10', 'Spearman ρ': 'ρ سبيرمان',
          'Top-10 buyers kept (right axis)': 'المتبقون من أكبر 10 مشترين (المحور الأيمن)', '% of printed total': '% من المجموع المطبوع',
          'Goods ÷ printed total': 'السلع ÷ المجموع المطبوع', 'Buyers + “other countries” ÷ printed total': 'المشترون + «بلدان أخرى» ÷ المجموع المطبوع',
          'Share of the year (%)': 'الحصة من العام (%)', 'Oil era': 'عصر النفط', 'Gold era': 'عصر الذهب', 'War years': 'سنوات الحرب',
          'Share of the good (%)': 'الحصة من السلعة (%)', 'All others': 'بقية البلدان', 'Q1': 'ر1', 'Q2': 'ر2', 'Q3': 'ر3', 'Q4': 'ر4'}
    SHA = {'ARE': 'الإمارات', 'SAU': 'السعودية', 'USA': 'الولايات المتحدة', 'GBR': 'المملكة المتحدة', 'KOR': 'كوريا الجنوبية', 'CHN': 'الصين'}
    for iso, (ar, en) in D['names'].items():
        AR.setdefault(en, SHA.get(iso, ar))
    for iso, en in SH.items():
        AR.setdefault(en, SHA.get(iso, D['names'].get(iso, [en])[0]))
    def tr(v):
        if isinstance(v, str):
            if v in AR: return AR[v]
            m = re.match(r'Share of exports, (\d{4}) \(%\)', v)
            return f'حصة الصادرات، {m.group(1)} (%)' if m else v
        return v
    for sp in specs.values():
        for k in ('title',):
            if k in sp: sp[k] = tr(sp[k])
        for ax in ('x', 'y', 'y2'):
            if isinstance(sp.get(ax), dict) and 'title' in sp[ax]: sp[ax]['title'] = tr(sp[ax]['title'])
        sp['cats'] = [tr(c) for c in sp['cats']]
        for se in sp['series']: se['name'] = tr(se['name'])


# ------------------------------------------------------------------ scatter: size of buyer vs direction of trend
TR = pd.read_csv(TAB + 'trend.csv'); TR = TR[TR.mean_value >= 10].copy(); TR['m'] = TR.mean_value / 1000
TR['grp'] = np.where(TR.r > 0.5, 0, np.where(TR.r < -0.5, 1, 2)); TR = TR.sort_values(['grp', 'm'], ascending=[True, False])
SHORTN = {'United Arab Emirates': 'UAE', 'United Kingdom': 'UK', 'Saudi Arabia': 'Saudi Arabia'}
def lab(row): return (row.m >= 100) or (abs(row.r) >= 0.7)
specs['scatter_trend'] = dict(type='scatter', w=6.2, h=3.6, legend='b',
    x=dict(title='Average annual purchases, US$ million (log scale)', min=0.01, max=10000, log=True),
    y=dict(title='Trend, Pearson r with year', min=-1, max=1, major=0.5, fmt='0.0'),
    rows=[(SHORTN.get(r.country, r.country), round(float(r.m), 3), round(float(r.r), 3), int(r.grp), bool(lab(r))) for r in TR.itertuples()],
    series=[dict(name='Rising (r > 0.5)', color='2166AC'), dict(name='Falling (r < −0.5)', color='B2182B'), dict(name='No clear trend', color='A6ADB4')])
if os.environ.get('CHART_LANG') == 'ar':
    sp = specs['scatter_trend']
    sp['x']['title'] = 'متوسط المشتريات السنوية، مليون دولار (مقياس لوغاريتمي)'; sp['y']['title'] = 'الاتجاه، معامل بيرسون r مع السنة'
    for se, n in zip(sp['series'], ['صاعد (r أكبر من 0.5)', 'هابط (r أقل من −0.5)', 'دون اتجاه واضح']): se['name'] = n
    iso_of = {r.country: r.iso for r in TR.itertuples()}
    sp['rows'] = [(tr(SHORTN.get(c, c)) if tr(SHORTN.get(c, c)) != SHORTN.get(c, c) else D['names'].get(iso_of.get(next((k for k, v in SHORTN.items() if v == c), c), ''), [c])[0], x, y, g, l) for c, x, y, g, l in sp['rows']]

# ------------------------------------------------------------------ XML
NS = 'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
def col_letter(i): return 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[i]
def txpr(sz=800, rot=None, bold=False, color='16212B'):
    r = f' rot="{rot}" vert="horz"' if rot is not None else ''
    return f'<c:txPr><a:bodyPr{r}/><a:lstStyle/><a:p><a:pPr{PPR}><a:defRPr sz="{sz}" b="{1 if bold else 0}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="{FONT}"/><a:cs typeface="{FONT}"/></a:defRPr></a:pPr><a:endParaRPr lang="en-GB"/></a:p></c:txPr>'
def rich(text, sz=800, rot=None, bold=False):
    r = f' rot="{rot}" vert="horz"' if rot is not None else ''
    return f'<c:title><c:tx><c:rich><a:bodyPr{r}/><a:lstStyle/><a:p><a:pPr{PPR}><a:defRPr sz="{sz}" b="{1 if bold else 0}"/></a:pPr><a:r><a:rPr lang="en-GB" sz="{sz}" b="{1 if bold else 0}"><a:solidFill><a:srgbClr val="16212B"/></a:solidFill><a:latin typeface="{FONT}"/></a:rPr><a:t>{escape(text)}</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>'
def line_sp(color, w=1.0, dash=None, nofill=True):
    d = f'<a:prstDash val="{dash}"/>' if dash else ''
    return f'<c:spPr>{"<a:noFill/>" if nofill else ""}<a:ln w="{int(w * 12700)}" cap="rnd"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>{d}<a:round/></a:ln></c:spPr>'
def fill_sp(color): return f'<c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>'
def patt_sp(color): return f'<c:spPr><a:pattFill prst="wdUpDiag"><a:fgClr><a:srgbClr val="{color}"/></a:fgClr><a:bgClr><a:srgbClr val="FFFFFF"/></a:bgClr></a:pattFill><a:ln w="6350"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln></c:spPr>'
def cat_xml(cats):
    n = len(cats)
    pts = ''.join(f'<c:pt idx="{i}"><c:v>{escape(str(c))}</c:v></c:pt>' for i, c in enumerate(cats))
    return f'<c:cat><c:strRef><c:f>Sheet1!$A$2:$A${n + 1}</c:f><c:strCache><c:ptCount val="{n}"/>{pts}</c:strCache></c:strRef></c:cat>'
def val_xml(vals, col):
    n = len(vals)
    pts = ''.join(f'<c:pt idx="{i}"><c:v>{v}</c:v></c:pt>' for i, v in enumerate(vals) if v is not None and not (isinstance(v, float) and np.isnan(v)))
    return f'<c:val><c:numRef><c:f>Sheet1!${col}$2:${col}${n + 1}</c:f><c:numCache><c:formatCode>General</c:formatCode><c:ptCount val="{n}"/>{pts}</c:numCache></c:numRef></c:val>'
def tx_xml(name, col): return f'<c:tx><c:strRef><c:f>Sheet1!${col}$1</c:f><c:strCache><c:ptCount val="1"/><c:pt idx="0"><c:v>{escape(name)}</c:v></c:pt></c:strCache></c:strRef></c:tx>'
def marker_xml(kind, color, size=5):
    if not kind: return '<c:marker><c:symbol val="none"/></c:marker>'
    return f'<c:marker><c:symbol val="{kind}"/><c:size val="{size}"/><c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:ln w="6350"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln></c:spPr></c:marker>'
def ser_xml(kind, i, s, cats):
    col = col_letter(i + 1); head = f'<c:idx val="{i}"/><c:order val="{i}"/>{tx_xml(s["name"], col)}'
    if kind == 'bar':
        dpts = ''.join(f'<c:dPt><c:idx val="{k}"/><c:invertIfNegative val="0"/><c:bubble3D val="0"/>{patt_sp(c)}</c:dPt>' for k, c in s.get('patt', {}).items())
        dpts += ''.join(f'<c:dPt><c:idx val="{k}"/><c:invertIfNegative val="0"/><c:bubble3D val="0"/>{fill_sp(c)}</c:dPt>' for k, c in s.get('pts', {}).items())
        return f'<c:ser>{head}{fill_sp(s["color"])}<c:invertIfNegative val="0"/>{dpts}{cat_xml(cats)}{val_xml(s["values"], col)}</c:ser>'
    if kind == 'area':
        return f'<c:ser>{head}{fill_sp(s["color"])}{cat_xml(cats)}{val_xml(s["values"], col)}</c:ser>'
    sp = '<c:spPr><a:ln w="19050"><a:noFill/></a:ln></c:spPr>' if s.get('noline') else line_sp(s['color'], s.get('width', 1.5), s.get('dash'))
    return f'<c:ser>{head}{sp}{marker_xml(s.get("marker"), s["color"], 6 if s.get("noline") else 5)}{cat_xml(cats)}{val_xml(s["values"], col)}<c:smooth val="0"/></c:ser>'
GRID = '<c:majorGridlines><c:spPr><a:ln w="6350"><a:solidFill><a:srgbClr val="E3E7EB"/></a:solidFill></a:ln></c:spPr></c:majorGridlines>'
AXLN = '<c:spPr><a:noFill/><a:ln w="6350"><a:solidFill><a:srgbClr val="8A95A0"/></a:solidFill></a:ln></c:spPr>'
def cat_ax(ax, cross, x, pos='b', delete=False):
    t = rich(x['title']) if x.get('title') else ''
    skip = f'<c:tickLblSkip val="{x["skip"]}"/>' if x.get('skip') else ''
    return (f'<c:catAx><c:axId val="{ax}"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="{1 if delete else 0}"/><c:axPos val="{pos}"/>{t}'
            f'<c:numFmt formatCode="General" sourceLinked="1"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="low"/>{AXLN}{txpr(750, x.get("rot"))}'
            f'<c:crossAx val="{cross}"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/>{skip}<c:noMultiLvlLbl val="0"/></c:catAx>')
def val_ax(ax, cross, y, pos='l', crosses='autoZero', grid=True, between='between'):
    sc = '<c:orientation val="minMax"/>' + (f'<c:max val="{y["max"]}"/>' if 'max' in y else '') + (f'<c:min val="{y["min"]}"/>' if 'min' in y else '')
    cr = '<c:crosses val="max"/>' if crosses == 'max' else '<c:crosses val="autoZero"/>'
    mu = f'<c:majorUnit val="{y["major"]}"/>' if 'major' in y else ''
    return (f'<c:valAx><c:axId val="{ax}"/><c:scaling>{sc}</c:scaling><c:delete val="0"/><c:axPos val="{pos}"/>{GRID if grid else ""}{rich(y["title"], 800, -5400000) if y.get("title") else ""}'
            f'<c:numFmt formatCode="{escape(y.get("fmt", "General"))}" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>'
            f'<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{txpr(750)}<c:crossAx val="{cross}"/>{cr}<c:crossBetween val="{between}"/>{mu}</c:valAx>')

def pie_xml(sp):
    s = sp['series'][0]; cats = sp['cats']; col = 'B'
    edge = '<a:ln w="12700"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln>'
    dpts = ''.join(f'<c:dPt><c:idx val="{k}"/><c:bubble3D val="0"/><c:spPr><a:solidFill><a:srgbClr val="{c}"/></a:solidFill>{edge}</c:spPr></c:dPt>' for k, c in s['pts'].items())
    hide = ''.join(f'<c:dLbl><c:idx val="{k}"/><c:delete val="1"/></c:dLbl>' for k, v in enumerate(s['values']) if v < sp.get('min_label', 5))
    light = {'C3C9CF', '6F97C2', 'C9A227', 'D4A20F', 'F28C28', '4A90C2'}
    dark = ''.join(f'<c:dLbl><c:idx val="{k}"/><c:numFmt formatCode="0%" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{txpr(750, bold=True, color="16212B")}<c:dLblPos val="ctr"/>'
                   '<c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="1"/><c:showBubbleSize val="0"/></c:dLbl>'
                   for k, c in s['pts'].items() if c in light and s['values'][k] >= sp.get('min_label', 5))
    hide = ''.join(sorted([hide] + [dark]))  # keep both; order fixed below
    items = {}
    for m in re.finditer(r'<c:dLbl><c:idx val="(\d+)"/>.*?</c:dLbl>', hide): items[int(m.group(1))] = m.group(0)
    hide = ''.join(items[k] for k in sorted(items))
    lbls = (f'<c:dLbls>{hide}<c:numFmt formatCode="0%" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{txpr(750, bold=True, color="FFFFFF")}<c:dLblPos val="ctr"/>'
            '<c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="1"/><c:showBubbleSize val="0"/>'
            '<c:showLeaderLines val="1"/></c:dLbls>')
    ser = f'<c:ser><c:idx val="0"/><c:order val="0"/>{tx_xml(s["name"], col)}{fill_sp(s["color"])}{dpts}{lbls}{cat_xml(cats)}{val_xml(s["values"], col)}</c:ser>'
    return f'<c:pieChart><c:varyColors val="1"/>{ser}<c:firstSliceAng val="0"/></c:pieChart>'

def scatter_xml(sp):
    rows = sp['rows']; out = []
    N = len(rows); a, b = 2, N + 1
    xs = ''.join(f'<c:pt idx="{i}"><c:v>{r[1]}</c:v></c:pt>' for i, r in enumerate(rows))
    for g, s in enumerate(sp['series']):
        idx = [i for i, r in enumerate(rows) if r[3] == g]
        if not idx: continue
        col = col_letter(3 + g)
        ys = ''.join(f'<c:pt idx="{i}"><c:v>{rows[i][2]}</c:v></c:pt>' for i in idx)
        lbl = ''.join(f'<c:dLbl><c:idx val="{i}"/><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-GB" sz="650"><a:solidFill><a:srgbClr val="16212B"/></a:solidFill><a:latin typeface="{FONT}"/></a:rPr><a:t>{escape(rows[i][0])}</a:t></a:r></a:p></c:rich></c:tx>'
                      f'<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr><c:dLblPos val="r"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbl>'
                      for i in idx if rows[i][4])
        dl = (f'<c:dLbls>{lbl}<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{txpr(650)}<c:dLblPos val="r"/><c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/>'
              f'<c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>')
        mk = (f'<c:marker><c:symbol val="circle"/><c:size val="6"/><c:spPr><a:solidFill><a:srgbClr val="{s["color"]}"><a:alpha val="85000"/></a:srgbClr></a:solidFill>'
              f'<a:ln w="6350"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln></c:spPr></c:marker>')
        out.append(f'<c:ser><c:idx val="{g}"/><c:order val="{g}"/>{tx_xml(s["name"], col)}<c:spPr><a:ln w="19050"><a:noFill/></a:ln></c:spPr>{mk}{dl}'
                   f'<c:xVal><c:numRef><c:f>Sheet1!$B${a}:$B${b}</c:f><c:numCache><c:formatCode>General</c:formatCode><c:ptCount val="{N}"/>{xs}</c:numCache></c:numRef></c:xVal>'
                   f'<c:yVal><c:numRef><c:f>Sheet1!${col}${a}:${col}${b}</c:f><c:numCache><c:formatCode>General</c:formatCode><c:ptCount val="{N}"/>{ys}</c:numCache></c:numRef></c:yVal><c:smooth val="0"/></c:ser>')
    body = '<c:scatterChart><c:scatterStyle val="lineMarker"/><c:varyColors val="0"/>' + ''.join(out) + '<c:axId val="201"/><c:axId val="202"/></c:scatterChart>'
    x, y = sp['x'], sp['y']
    xa = (f'<c:valAx><c:axId val="201"/><c:scaling><c:logBase val="10"/><c:orientation val="minMax"/><c:max val="{x["max"]}"/><c:min val="{x["min"]}"/></c:scaling><c:delete val="0"/><c:axPos val="b"/>'
          f'{GRID}{rich(x["title"], 800)}<c:numFmt formatCode="#,##0.##" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="low"/>{AXLN}{txpr(750)}'
          f'<c:crossAx val="202"/><c:crossesAt val="{y["min"]}"/><c:crossBetween val="midCat"/></c:valAx>')
    ya = (f'<c:valAx><c:axId val="202"/><c:scaling><c:orientation val="minMax"/><c:max val="{y["max"]}"/><c:min val="{y["min"]}"/></c:scaling><c:delete val="0"/><c:axPos val="l"/>'
          f'{GRID}{rich(y["title"], 800, -5400000)}<c:numFmt formatCode="{y["fmt"]}" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="low"/>'
          f'<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{txpr(750)}<c:crossAx val="201"/><c:crossesAt val="{x["min"]}"/><c:crossBetween val="midCat"/><c:majorUnit val="{y["major"]}"/></c:valAx>')
    return body, xa + ya
def chart_xml(sp):
    t, cats, ser = sp['type'], sp.get('cats'), sp['series']
    x = sp.get('x', {})
    if t == 'scatter':
        body, axes = scatter_xml(sp)
    elif t == 'pie':
        body, axes = pie_xml(sp), ''
    elif t == 'bar':
        body = (f'<c:barChart><c:barDir val="col"/><c:grouping val="{sp.get("grouping", "clustered")}"/><c:varyColors val="0"/>' + ''.join(ser_xml('bar', i, s, cats) for i, s in enumerate(ser)) +
                f'<c:gapWidth val="{sp.get("gap", 50)}"/>' + ('<c:overlap val="100"/>' if sp.get('grouping') in ('stacked', 'percentStacked') else '<c:overlap val="-10"/>') + '<c:axId val="101"/><c:axId val="102"/></c:barChart>')
        axes = cat_ax(101, 102, x) + val_ax(102, 101, sp['y'])
    elif t == 'area':
        body = f'<c:areaChart><c:grouping val="{sp["grouping"]}"/><c:varyColors val="0"/>' + ''.join(ser_xml('area', i, s, cats) for i, s in enumerate(ser)) + '<c:axId val="101"/><c:axId val="102"/></c:areaChart>'
        axes = cat_ax(101, 102, x) + val_ax(102, 101, sp['y'], between='midCat')
    elif t == 'line':
        body = '<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>' + ''.join(ser_xml('line', i, s, cats) for i, s in enumerate(ser)) + '<c:marker val="1"/><c:axId val="101"/><c:axId val="102"/></c:lineChart>'
        axes = cat_ax(101, 102, x) + val_ax(102, 101, sp['y'])
    else:  # combo: bars on primary, line on secondary
        bars = [(i, s) for i, s in enumerate(ser) if s.get('kind') == 'bar']; lines = [(i, s) for i, s in enumerate(ser) if s.get('kind') == 'line']
        body = ('<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>' + ''.join(ser_xml('bar', i, s, cats) for i, s in bars) + '<c:gapWidth val="40"/><c:axId val="101"/><c:axId val="102"/></c:barChart>'
                '<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>' + ''.join(ser_xml('line', i, s, cats) for i, s in lines) + '<c:marker val="1"/><c:axId val="103"/><c:axId val="104"/></c:lineChart>')
        axes = cat_ax(101, 102, x) + val_ax(102, 101, sp['y']) + cat_ax(103, 104, {}, delete=True) + val_ax(104, 103, sp['y2'], pos='r', crosses='max', grid=False)
    legend = '' if sp.get('legend') == 'none' else f'<c:legend><c:legendPos val="{sp.get("legend", "b")}"/><c:overlay val="0"/>{txpr(750)}</c:legend>'
    title = rich(sp['title'], 950, bold=True) + '<c:autoTitleDeleted val="0"/>' if sp.get('title') else '<c:autoTitleDeleted val="1"/>'
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><c:chartSpace {NS}><c:date1904 val="0"/><c:lang val="en-GB"/><c:roundedCorners val="0"/>'
            f'<c:chart>{title}<c:plotArea><c:layout/>{body}{axes}<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr></c:plotArea>{legend}<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>'
            f'<c:spPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>{txpr(800)}'
            f'<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>')
def workbook(sp):
    wb = Workbook(); ws = wb.active; ws.title = 'Sheet1'
    if sp['type'] == 'scatter':
        ws.append(['Buyer', 'Average annual purchases (US$ m)', 'Trend r'] + [s['name'] for s in sp['series']])
        for r in sp['rows']:
            ys = [None] * len(sp['series']); ys[r[3]] = r[2]
            ws.append([r[0], r[1], r[2]] + ys)
        b = io.BytesIO(); wb.save(b); return b.getvalue()
    ws.cell(1, 1, '')
    for j, s in enumerate(sp['series']): ws.cell(1, j + 2, s['name'])
    for i, c in enumerate(sp['cats']):
        ws.cell(i + 2, 1, str(c))
        for j, s in enumerate(sp['series']):
            v = s['values'][i]
            if v is not None and not (isinstance(v, float) and np.isnan(v)): ws.cell(i + 2, j + 2, float(v))
    b = io.BytesIO(); wb.save(b); return b.getvalue()

# ------------------------------------------------------------------ inject
zin = zipfile.ZipFile(DOCX); files = {n: zin.read(n) for n in zin.namelist()}; zin.close()
doc = files['word/document.xml'].decode('utf8')
rels = files['word/_rels/document.xml.rels'].decode('utf8')
ct = files['[Content_Types].xml'].decode('utf8')
n = 0
for key in re.findall(r'§CHART:([a-z_0-9]+)§', doc):
    sp = specs[key]; n += 1; rid = f'rIdChart{n}'
    files[f'word/charts/chart{n}.xml'] = chart_xml(sp).encode('utf8')
    files[f'word/charts/_rels/chart{n}.xml.rels'] = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/package" Target="../embeddings/Microsoft_Excel_Worksheet{n}.xlsx"/></Relationships>').encode('utf8')
    files[f'word/embeddings/Microsoft_Excel_Worksheet{n}.xlsx'] = workbook(sp)
    rels = rels.replace('</Relationships>', f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="charts/chart{n}.xml"/></Relationships>')
    ct = ct.replace('</Types>', f'<Override PartName="/word/charts/chart{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/></Types>')
    cx, cy = int(sp['w'] * EMU), int(sp['h'] * EMU)
    drawing = (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
               f'<wp:docPr id="{5000 + n}" name="Chart {n}" descr="{escape(sp.get("title", key))}"/><wp:cNvGraphicFramePr/>'
               f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
               f'<c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="{rid}"/>'
               f'</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
    doc, k = re.subn(r'<w:r>(?:(?!</w:r>).)*?§CHART:' + key + r'§(?:(?!</w:r>).)*?</w:r>', lambda m: drawing, doc, count=1, flags=re.S)
    assert k == 1, key
if 'Extension="xlsx"' not in ct:
    ct = ct.replace('<Default ', '<Default ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" Extension="xlsx"/><Default ', 1)
files['word/document.xml'] = doc.encode('utf8'); files['word/_rels/document.xml.rels'] = rels.encode('utf8'); files['[Content_Types].xml'] = ct.encode('utf8')
with zipfile.ZipFile(DOCX, 'w', zipfile.ZIP_DEFLATED) as z:
    order = ['[Content_Types].xml'] + [f for f in files if f != '[Content_Types].xml']
    for f in order: z.writestr(f, files[f])
print('native charts:', n)
