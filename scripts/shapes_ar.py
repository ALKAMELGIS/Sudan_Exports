# Arabic text for the editable figures (used by native_shapes.py when SHAPES_LANG=ar)
import re
WORDS = {
 'China': 'الصين', 'Japan': 'اليابان', 'UAE': 'الإمارات', 'Indonesia': 'إندونيسيا', 'India': 'الهند', 'Germany': 'ألمانيا', 'Canada': 'كندا',
 'Egypt': 'مصر', 'Australia': 'أستراليا', 'Türkiye': 'تركيا', 'France': 'فرنسا', 'United States': 'الولايات المتحدة', 'Mexico': 'المكسيك',
 'Sweden': 'السويد', 'Algeria': 'الجزائر', 'Bangladesh': 'بنغلاديش', 'Port Sudan': 'بورتسودان', 'Saudi Arabia': 'السعودية',
 'Halaib Triangle': 'مثلث حلايب', 'SUDAN': 'السودان', 'EGYPT': 'مصر', "Sudan's north-east": 'شمال شرق السودان', '22°N': '22° شمالًا',
 'Main good bought, by buyer': 'السلعة الرئيسية التي اشتراها كل مشترٍ', 'Exports by buyer, 2024': 'الصادرات بحسب المشتري، 2024',
 'Trend of purchases, 2003–2025 (Pearson r)': 'اتجاه المشتريات، 2003–2025 (معامل بيرسون r)',
 'r < −0.5, falling': 'r أقل من −0.5، تراجع', 'r > 0.5, rising': 'r أكبر من 0.5، صعود',
 '−0.5 to −0.15': 'من −0.5 إلى −0.15', '−0.15 to 0.15': 'من −0.15 إلى 0.15', '0.15 to 0.5': 'من 0.15 إلى 0.5',
 # pipeline diagram
 '1  SOURCE': '1  المصدر', '2  EXTRACTION AND RECONCILIATION': '2  الاستخراج والمطابقة', '3  DATA AND SYSTEM': '3  البيانات والنظام',
 'CBoS Foreign Trade': 'الموجز الإحصائي للتجارة', 'Statistical Digest': 'الخارجية – بنك السودان المركزي',
 '24 issues, 2003 to Jan–Sep 2026': '24 عددًا، 2003 حتى يناير–سبتمبر 2026', 'bilingual PDF, US$ thousand': 'ملفات PDF ثنائية اللغة، بآلاف الدولارات',
 'Tables used: summary, goods,': 'الجداول المستخدمة: الملخص، السلع،', 'buyers (monthly), buyers × goods,': 'المشترون (شهريًا)، المشترون × السلع،',
 'petroleum split, quarterly': 'تقسيم البترول، الربعية',
 'Parallel table extraction': 'استخراج متوازٍ للجداول', 'eight workers, three years each; one table per request,': 'ثمانية عاملين، ثلاث سنوات لكل منهم؛ جدول واحد لكل طلب،',
 'verbatim rows; months re-ordered December→January': 'صفوف حرفية؛ الأشهر مرتبة من ديسمبر إلى يناير',
 'Accept a figure only if it reconciles': 'لا يُقبل رقم إلا إذا طابق المجاميع',
 'goods sum ≈ printed total · petroleum + non-petroleum = total': 'مجموع السلع ≈ المجموع المطبوع · البترول + غير البترولي = المجموع',
 'buyers + “other countries” = total · crude $20–130/bbl': 'المشترون + «بلدان أخرى» = المجموع · الخام 20–130 دولارًا للبرميل',
 'quantity/value swaps resolved by the totals; else null + note': 'تبادل الكمية/القيمة يُحسم بالمجاميع؛ وإلا قيمة فارغة + ملاحظة',
 'no estimation, no imputation': 'لا تقدير ولا تعويض للقيم',
 'data.json (168 KB)': 'data.json (168 ك.ب)', 'years × {total, petroleum, goods, buyers,': 'السنوات × {المجموع، البترول، السلع، المشترون،',
 'buyers × goods, quarters, notes, source PDF}': 'المشترون × السلع، الأرباع، الملاحظات، ملف المصدر}',
 'ISO 3166-1 alpha-3 · 25 harmonised goods': 'رموز ISO 3166-1 الثلاثية · 25 سلعة موحّدة', 'Assets': 'الملفات المساندة',
 'world.json: Natural Earth 1:50m, simplified,': 'world.json: Natural Earth بمقياس 1:50 مليون، مبسّطة،',
 'quantised (156 KB) · flags.json: 81 SVG flags': 'ومكمّاة (156 ك.ب) · flags.json: 81 علمًا بصيغة SVG',
 'as data URIs (444 KB)': 'مضمّنة في الملف (444 ك.ب)',
 '4  INTERACTIVE CLIENT (one HTML page, D3.js v7, no server)': '4  الواجهة التفاعلية (صفحة HTML واحدة، D3.js v7، بلا خادم)',
 'State': 'الحالة', 'year · report (Q1–Q4) · goods': 'السنة · التقرير (ر1–ر4) · السلع',
 'selected/hovered buyer · colour mode': 'المشتري المحدد/تحت المؤشر · نمط التلوين', 'flow style · projection · zoom': 'نمط التدفق · الإسقاط · التكبير',
 'region filter · chart order': 'تصفية الإقليم · ترتيب المخطط', 'Coordinated views': 'عروض مترابطة',
 'globe / Equal Earth map: fills, 3D columns, flows, ring': 'الكرة / خريطة Equal Earth: تعبئة، أعمدة ثلاثية، تدفقات، حلقة',
 'panel: total, sentence, goods bars, buyer comparison': 'اللوحة: المجموع، الجملة، أشرطة السلع، مقارنة المشتري',
 'era timeline with Play · interactive legend': 'خط زمني للعصور مع تشغيل · مفتاح تفاعلي',
 'buyers chart (ranked / by region) · About sheet': 'مخطط المشترين (مرتب / بالإقليم) · صفحة «حول»',
 'Derived on the fly': 'تُحسب لحظيًا', 'shares against the matching base (cperiod)': 'الحصص مقابل الأساس المطابق (cperiod)',
 'quantile value bands (40/65/82/93%)': 'فئات القيمة بالمئينات (40/65/82/93%)',
 'main good per buyer · Pearson r trend': 'السلعة الرئيسية لكل مشترٍ · اتجاه بيرسون r',
 'sea-route waypoints · label collision boxes': 'نقاط الطرق البحرية · منع تداخل التسميات',
}
GOODS = {'Petroleum': 'بترول', 'Other': 'أخرى', 'Sesame': 'سمسم', 'Cotton': 'قطن', 'Gold': 'ذهب', 'Gum arabic': 'صمغ عربي',
         'Groundnuts': 'فول سوداني', 'Livestock': 'ماشية', 'Sorghum': 'ذرة رفيعة', 'Hides and skins': 'جلود', 'Melon seeds': 'بذور البطيخ',
         'No goods split': 'دون تقسيم سلعي'}
def money(m):
    v, u = m.group(1), m.group(2)
    return f'{v} ' + {'bn': 'مليار $', 'm': 'مليون $', 'k': 'ألف $'}[u]
def ar(t):
    t = t.replace('&lt;', '<')
    if t in WORDS: return WORDS[t]
    m = re.match(r'^(.*?) \$([\d.]+)(bn|m|k)$', t)
    if m and m.group(1) in GOODS: return GOODS[m.group(1)] + ' ' + money(re.match(r'\$([\d.]+)(bn|m|k)', '$' + m.group(2) + m.group(3)))
    t = re.sub(r'\$([\d.]+)(bn|m|k)', money, t)
    t = t.replace('under ', 'أقل من ').replace('over ', 'أكثر من ').replace(' to ', ' إلى ')
    return t
