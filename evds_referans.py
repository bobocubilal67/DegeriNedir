import os, json, sys, datetime, urllib.request, urllib.error

BASE = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
KEY = os.environ.get("EVDS_KEY", "").strip()
if not KEY:
    print("EVDS_KEY bos.")
    sys.exit(1)

hata = 0

def get(path):
    global hata
    req = urllib.request.Request(BASE + path, headers={"key": KEY, "User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        hata += 1
        govde = ""
        if isinstance(e, urllib.error.HTTPError):
            try:
                govde = e.read().decode("utf-8")[:300]
            except Exception:
                pass
        print("HATA", path[:120], repr(e)[:150], govde)
        return None

liste = get("serieList/type=json&code=bie_birimfiyat")
if not isinstance(liste, list):
    print("Seri listesi alinamadi")
    sys.exit(1)

SON = " Konut Birim Fiyatları"
seriler = {}
for s in liste:
    ad = str(s.get("SERIE_NAME", "")).strip()
    kod = s.get("SERIE_CODE")
    if kod and ad.endswith(SON):
        seriler[kod] = ad[: -len(SON)].strip()
print("Il serisi sayisi:", len(seriler))

bugun = datetime.date.today()
bas = f"01-01-{bugun.year - 2}"
iller = {}
kodlar = list(seriler)
for i in range(0, len(kodlar), 20):
    parca = kodlar[i:i + 20]
    veri = get("series=" + "-".join(parca) + f"&startDate={bas}&endDate=31-12-2099&type=json")
    if not isinstance(veri, dict):
        continue
    items = veri.get("items", [])
    if i == 0:
        print("Ornek kayit:", str(items[:1])[:300])
    for kod in parca:
        anahtar = kod.replace(".", "_")
        son = None
        for it in items:
            v = it.get(anahtar)
            if v not in (None, ""):
                try:
                    son = (float(v), str(it.get("Tarih", "")))
                except ValueError:
                    pass
        if son:
            iller[seriler[kod]] = {"fiyat": round(son[0]), "donem": son[1]}

print("Veri gelen il sayisi:", len(iller))
for ad in ("Türkiye", "Zonguldak", "Bartın"):
    print(ad, iller.get(ad))

if len(iller) < 10:
    print("Yeterli veri yok, dosya yazilmadi.")
    sys.exit(1)

cikti = {"kaynak": "TCMB EVDS Konut Birim Fiyatları (TL/m2)", "guncelleme": bugun.isoformat(), "iller": iller}
with open("referans.json", "w", encoding="utf-8") as f:
    json.dump(cikti, f, ensure_ascii=False, indent=1)
print("referans.json yazildi")
