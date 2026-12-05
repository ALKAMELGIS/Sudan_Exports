import json, glob, os, sys, re
NOTES = "data/extraction"
GEO = "build/names.json"
OUT = "web/data.json"

COM = {
 "gold": ("ذهب", "Gold", "#d4a20f"), "crude_oil": ("نفط خام", "Crude oil", "#1f2428"),
 "petroleum_products": ("مشتقات بترولية", "Petroleum products", "#6b7782"),
 "livestock": ("ماشية حية", "Livestock", "#2f7d4f"), "meat": ("لحوم", "Meat", "#c0392b"),
 "sesame": ("سمسم", "Sesame", "#f28c28"), "gum_arabic": ("صمغ عربي", "Gum arabic", "#b5651d"),
 "cotton": ("قطن", "Cotton", "#4a90c2"), "groundnuts": ("فول سوداني", "Groundnuts", "#7b4a2a"),
 "sorghum": ("ذرة", "Sorghum", "#a8a23a"), "hibiscus": ("كركدي", "Hibiscus", "#8e1b4b"),
 "melon_seeds": ("حب البطيخ", "Melon seeds", "#2a9d8f"), "sugar": ("سكر", "Sugar", "#d98cb3"),
 "molasses": ("مولاص", "Molasses", "#5d3a1a"), "ethanol": ("إيثانول", "Ethanol", "#7a6fb0"),
 "cake_meal": ("أمباز", "Cake and meal", "#b9a16b"), "hides_skins": ("جلود", "Hides and skins", "#8d6e63"),
 "fodder": ("أعلاف", "Fodder", "#9bbf5e"), "chromite": ("كروم", "Chromite", "#455a64"),
 "petroleum": ("بترول ومشتقاته", "Petroleum", "#3a434b"),
 "kerosene": ("كيروسين", "Kerosene", "#8a959f"), "fuel_oil": ("فيرنس", "Fuel oil", "#4d5760"),
 "vegetable_oils": ("زيوت نباتية", "Vegetable oils", "#c2b43a"),
 "other_agricultural": ("منتجات زراعية أخرى", "Other agricultural", "#86a873"),
 "chickpea": ("كبكبي", "Chickpea", "#d2b48c"),
 "minerals": ("معادن أخرى", "Other minerals", "#607d8b"),
 "manufactured_goods": ("سلع مصنعة", "Manufactured goods", "#9575cd"),
 "other": ("أخرى", "Other", "#a6adb4"),
}
PALETTE = ["#3f7f6f", "#a05a8a", "#5a6fa0", "#b0774a", "#6f8f2f", "#8a6a4f", "#4a8fb0"]

def num(v):
    if v is None: return None
    if isinstance(v, (int, float)): return float(v)
    try: return float(str(v).replace(",", ""))
    except: return None

names = json.load(open(GEO))
years, extra = [], {}
for f in sorted(glob.glob(os.path.join(NOTES, "data_*.json"))):
    try: d = json.load(open(f))
    except Exception as e:
        print("BAD", f, e); continue
    y = {"year": int(d["year"]), "report": d.get("report"), "period": d.get("period", "Jan-Dec"),
         "page": d.get("source_page"), "pdf": d.get("pdf_url"),
         "total": num(d.get("total")), "petroleum": num(d.get("petroleum")),
         "non_petroleum": num(d.get("non_petroleum")),
         "other_countries_value": num(d.get("other_countries_value")),
         "notes": (d.get("checks") or {}).get("notes", [])[:4]}
    cm = {}
    for c in d.get("by_commodity") or []:
        k, v = c.get("key"), num(c.get("value"))
        if not k or v is None: continue
        k = re.sub(r"[^a-z0-9_]", "_", k.lower())
        cm[k] = cm.get(k, 0) + v
        if k not in COM and k not in extra:
            extra[k] = (c.get("name_ar") or k, c.get("name_en") or k, PALETTE[len(extra) % len(PALETTE)])
    # fold sub-items into their parents so the commodity list adds up to the total
    PET = ["benzine","kerosene","butagas","mixed_butagas","furnace_oil","fuel_oil","gas_oil","lpg","naphtha","diesel","other_petroleum_products"]
    LIV = ["sheep","goats","camels","cattle","other_livestock"]
    subs = [k for k in PET if k in cm]
    if subs:
        if "petroleum_products" in cm and cm["petroleum_products"]:
            for k in subs: cm.pop(k)
        else:
            cm["petroleum_products"] = sum(cm.pop(k) for k in subs)
    if "livestock" in cm and cm["livestock"]:
        for k in LIV: cm.pop(k, None)
    cm = {k: v for k, v in cm.items() if v}
    if y["total"]:
        over = sum(cm.values()) - y["total"]
        minor = [k for k in ("melon_seeds","hibiscus","molasses","chromite") if k in cm]
        if over > y["total"] * 0.003 and "other" in cm and minor and abs(sum(cm[k] for k in minor) - over) < y["total"] * 0.002:
            cm["other"] -= sum(cm[k] for k in minor)
            y["notes"] = y["notes"] + ["حب البطيخ والكركدي والمولاص والكروم مفصولة من بند «أخرى»"]
    y["commodities"] = cm
    if d.get("by_country_period"):
        y["cperiod"] = d["by_country_period"]
        y["ctotal"] = 1816066.38 if y["year"] == 2026 else None
    ct = {}
    for c in d.get("by_country") or []:
        iso, v = (c.get("iso3") or "").upper(), num(c.get("value"))
        if len(iso) != 3 or v is None or v <= 0: continue
        ct[iso] = ct.get(iso, 0) + v
        if iso not in names and c.get("name_ar"): names[iso] = [c["name_ar"], c.get("name_en") or iso]
    y["countries"] = ct
    cc = {}
    for c in d.get("country_commodity") or []:
        iso, k, v = (c.get("iso3") or "").upper(), c.get("key"), num(c.get("value"))
        if len(iso) != 3 or not k or v is None or v <= 0: continue
        k = re.sub(r"[^a-z0-9_]", "_", k.lower())
        cc.setdefault(iso, {})[k] = cc.get(iso, {}).get(k, 0) + v
    y["cc"] = cc
    qs = []
    for q in d.get("quarters") or []:
        qc = {}
        for c in q.get("by_country") or []:
            iso, v = (c.get("iso3") or "").upper(), num(c.get("value"))
            if len(iso) == 3 and v and v > 0: qc[iso] = qc.get(iso, 0) + v
        if q.get("q") in ("Q1", "Q2", "Q3", "Q4"):
            qs.append({"q": q["q"], "total": num(q.get("total")), "countries": qc})
    y["quarters"] = qs
    if y["total"] is None: y["total"] = sum(cm.values()) or sum(ct.values()) or None
    if y["petroleum"] is not None and y["non_petroleum"] is None and y["total"]:
        y["non_petroleum"] = y["total"] - y["petroleum"]
    # sanity report
    sc, sct = sum(cm.values()), sum(ct.values()) + (y["other_countries_value"] or 0)
    print(y["year"], y["period"], "total", y["total"], "comm%", round(sc / y["total"] * 100, 1) if y["total"] else None,
          "ctry%", round(sct / y["total"] * 100, 1) if y["total"] else None, "n_ctry", len(ct), "n_cc", len(cc),
          "q", [q["q"] for q in qs if q["countries"]])
    years.append(y)

years.sort(key=lambda y: y["year"])
coms = {k: {"ar": a, "en": e, "color": c} for k, (a, e, c) in {**COM, **extra}.items()}
used = {iso for y in years for iso in list(y["countries"]) + list(y["cc"])}
REG = {}
for r, l in {"Middle East": "ARE SAU QAT OMN KWT BHR JOR LBN SYR IRQ YEM TUR CYP",
 "Africa": "AGO BDI COD COM DJI DZA EGY ERI ETH KEN LBY MAR MDG MUS MWI NAM NGA RWA SOM SSD SWZ SYC TUN UGA ZMB ZWE",
 "Asia": "BGD CHN HKG IDN IND JPN KOR MYS PAK SGP THA TWN",
 "Europe": "AUT BEL BGR CHE CZE DEU DNK ESP FIN FRA GBR GRC HUN IRL ITA MLT NLD NOR POL PRT ROU RUS SWE UKR",
 "Americas": "BRA CAN MEX USA", "Oceania": "AUS"}.items():
    for i in l.split(): REG[i] = r
json.dump({"years": years, "regions": REG, "commodities": coms, "names": {k: v for k, v in names.items()}},
          open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("wrote", OUT, os.path.getsize(OUT), "unknown iso:", sorted(i for i in used if i not in names), "extra commodities:", list(extra))
