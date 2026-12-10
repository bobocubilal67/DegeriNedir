import os, re, json, sys, time, datetime, urllib.request, urllib.error

BASE = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
KEY = os.environ.get("EVDS_KEY", "").strip()
if not KEY:
    print("EVDS_KEY bos.")
    sys.exit(1)

hata = 0

def get(path):
    global hata
    for deneme in range(4):
        req = urllib.request.Request(BASE + path, headers={"key": KEY, "User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            kalici = isinstance(e, urllib.error.HTTPError) and e.code in (400, 401, 403, 404)
            if kalici or deneme == 3:
                hata += 1
                if hata <= 6:
                    govde = ""
                    if isinstance(e, urllib.error.HTTPError):
                        try:
                            govde = e.read().decode("utf-8")[:200]
                        except Exception:
                            pass
                    print("HATA", path[:100], repr(e)[:120], govde)
                return None
            time.sleep(3 * (deneme + 1))

def oku(liste, son_ek):
    seriler = {}
    for s in liste:
        ad = str(s.get("SERIE_NAME", "")).strip()
        kod = s.get("SERIE_CODE")
        if kod and ad.endswith(son_ek):
            seriler[kod] = ad[: -len(son_ek)].strip()
    bugun = datetime.date.today()
    bas = f"01-01-{bugun.year - 2}"
    sonuc = {}
    kodlar = list(seriler)
    for i in range(0, len(kodlar), 10):
        parca = kodlar[i:i + 10]
        veri = get("series=" + "-".join(parca) + f"&startDate={bas}&endDate=31-12-2099&type=json")
        if not isinstance(veri, dict):
            continue
        items = veri.get("items", [])
        for kod in parca:
            anahtar = kod.replace(".", "_")
            vals = {}
            son = None
            for it in items:
                v = it.get(anahtar)
                if v not in (None, ""):
                    try:
                        fv = float(v)
                        t = str(it.get("Tarih", ""))
                        vals[t] = fv
                        son = (fv, t)
                    except ValueError:
                        pass
            if son:
                yoy = None
                m = re.match(r"^(\d{4})(.*)$", son[1])
                if m:
                    onceki = vals.get(f"{int(m.group(1)) - 1}{m.group(2)}")
                    if onceki:
                        yoy = round((son[0] / onceki - 1) * 100, 1)
                sonuc[seriler[kod]] = (son[0], son[1], yoy)
    return seriler, sonuc

def kira_listesi():
    for kod in ("bie_bk", "bie_birimkira"):
        l = get(f"serieList/type=json&code={kod}")
        if isinstance(l, list) and any(str(s.get("SERIE_CODE", "")).startswith("TP.BK.") for s in l):
            print("Kira grubu:", kod)
            return l
    print("Kira grubu tahminle bulunamadi, taraniyor...")
    cats = get("categories/type=json")
    if not isinstance(cats, list):
        return None
    for c in cats:
        cid = int(float(c.get("CATEGORY_ID")))
        gruplar = get(f"datagroups/mode=2&code={cid}&type=json")
        if not isinstance(gruplar, list):
            continue
        for g in gruplar:
            ad = str(g.get("DATAGROUP_NAME", "")).lower()
            if "birim" in ad and "kira" in ad:
                l = get("serieList/type=json&code=" + str(g.get("DATAGROUP_CODE")))
                if isinstance(l, list) and l:
                    print("Kira grubu:", g.get("DATAGROUP_CODE"), "|", g.get("DATAGROUP_NAME"))
                    return l
    return None

fl = get("serieList/type=json&code=bie_birimfiyat")
if not isinstance(fl, list):
    print("Fiyat seri listesi alinamadi")
    sys.exit(1)
fs, fiyat = oku(fl, " Konut Birim Fiyatları")
print("Fiyat serisi:", len(fs), "| veri gelen:", len(fiyat))

iller = {}
try:
    with open("referans.json", encoding="utf-8") as f:
        iller = json.load(f).get("iller", {})
    print("Onceki dosyadan il sayisi:", len(iller))
except Exception:
    pass
for ad, v in fiyat.items():
    iller.setdefault(ad, {})
    iller[ad]["fiyat"] = round(v[0])
    iller[ad]["donem"] = v[1]
    if v[2] is not None:
        iller[ad]["degisim"] = v[2]

kl = kira_listesi()
if kl:
    ks, kira = oku(kl, " Konut Birim Kiraları")
    print("Kira serisi:", len(ks), "| veri gelen:", len(kira))
    for ad, v in kira.items():
        if ad in iller:
            iller[ad]["kira"] = round(v[0], 1)
            iller[ad]["kira_donem"] = v[1]
else:
    print("Kira verisi bulunamadi, sadece fiyat yazilacak.")

for ad in ("Türkiye", "Zonguldak", "Bartın"):
    print(ad, iller.get(ad))

if len(iller) < 10:
    print("Yeterli veri yok, dosya yazilmadi.")
    sys.exit(1)

cikti = {"kaynak": "TCMB EVDS (TL/m2)", "guncelleme": datetime.date.today().isoformat(), "iller": iller}
with open("referans.json", "w", encoding="utf-8") as f:
    json.dump(cikti, f, ensure_ascii=False, indent=1)
print("referans.json yazildi")
