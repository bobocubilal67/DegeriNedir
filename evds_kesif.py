import os, json, sys, urllib.request

BASE = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
KEY = os.environ.get("EVDS_KEY", "").strip()
if not KEY:
    print("EVDS_KEY bos. Secret adini kontrol et.")
    sys.exit(1)

def get(path):
    req = urllib.request.Request(BASE + path, headers={"key": KEY, "User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print("HATA", path, repr(e)[:200])
        return None

cats = get("categories/type=json")
print("Kategori cevabi:", str(cats)[:300])
if not isinstance(cats, list):
    sys.exit(1)

bulunan = []
for c in cats:
        cid = int(c.get("CATEGORY_ID"))
    gruplar = get(f"datagroups/mode=2&code={cid}&type=json")
    if not isinstance(gruplar, list):
        continue
    for g in gruplar:
        ad = str(g.get("DATAGROUP_NAME", ""))
        if "konut" in ad.lower():
            bulunan.append((g.get("DATAGROUP_CODE"), ad))

print("Konut veri gruplari:", len(bulunan))
for kod, ad in bulunan:
    print("\n== GRUP", kod, "|", ad)
    seriler = get(f"serieList/type=json&code={kod}")
    if not isinstance(seriler, list):
        continue
    print("seri sayisi:", len(seriler))
    for s in seriler[:3]:
        print("  ornek:", s.get("SERIE_CODE"), "|", str(s.get("SERIE_NAME"))[:90])
    for s in seriler:
        n = str(s.get("SERIE_NAME"))
        if any(k in n for k in ("Zonguldak", "Bart", "ZONGULDAK", "BART")):
            print("  IL:", s.get("SERIE_CODE"), "|", n[:90])
