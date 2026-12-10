import os, re, json, sys, time, math, datetime, urllib.request, urllib.error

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

def sira(it, i):
    try:
        return int(it.get("UNIXTIME", {}).get("$numberLong"))
    except Exception:
        return i

def oku(liste, son_ek, bas_yil):
    """Her seri icin zaman sirali [(tarih, deger)] listesi dondurur."""
    seriler = {}
    for s in liste:
        ad = str(s.get("SERIE_NAME", "")).strip()
        kod = s.get("SERIE_CODE")
        if kod and ad.endswith(son_ek):
            seriler[kod] = ad[: -len(son_ek)].strip()
    sonuc = {}
    kodlar = list(seriler)
    for i in range(0, len(kodlar), 10):
        parca = kodlar[i:i + 10]
        veri = get("series=" + "-".join(parca) + f"&startDate=01-01-{bas_yil}&endDate=31-12-2099&type=json")
        if not isinstance(veri, dict):
            continue
        items = sorted(enumerate(veri.get("items", [])), key=lambda p: sira(p[1], p[0]))
        for kod in parca:
            anahtar = kod.replace(".", "_")
            dizi = []
            for _, it in items:
                v = it.get(anahtar)
                if v not in (None, ""):
                    try:
                        dizi.append((str(it.get("Tarih", "")), float(v)))
                    except ValueError:
                        pass
            if dizi:
                sonuc[seriler[kod]] = dizi
    return seriler, sonuc

def yil_once(t, n):
    m = re.match(r"^(\d{4})(.*)$", t)
    return f"{int(m.group(1)) - n}{m.group(2)}" if m else None

def istatistik(dizi):
    """Fiyat serisinden artis oranlari ve model tahmini (yuzde)."""
    d = dict(dizi)
    t, son = dizi[-1]
    def oran(n):
        o = d.get(yil_once(t, n))
        return (son / o - 1) * 100 if o else None
    yoy = oran(1)
    c3 = ((son / d[yil_once(t, 3)]) ** (1 / 3) - 1) * 100 if d.get(yil_once(t, 3)) else None
    c5 = ((son / d[yil_once(t, 5)]) ** (1 / 5) - 1) * 100 if d.get(yil_once(t, 5)) else None
    yoys = []
    for tt, v in dizi[-12:]:
        o = d.get(yil_once(tt, 1))
        if o:
            yoys.append((v / o - 1) * 100)
    vol = None
    if len(yoys) >= 4:
        ort = sum(yoys) / len(yoys)
        vol = math.sqrt(sum((x - ort) ** 2 for x in yoys) / len(yoys))
    parcalar = [(0.4, yoy), (0.3, c3), (0.3, c5)]
    parcalar = [(w, x) for w, x in parcalar if x is not None]
    if not parcalar:
        return None
    taban = sum(w * x for w, x in parcalar) / sum(w for w, _ in parcalar)
    yay = min(max(vol if vol is not None else abs(taban) / 2, 3), 25)
    r = lambda x: None if x is None else round(x, 1)
    return {"degisim": r(yoy), "cagr3": r(c3), "cagr5": r(c5), "vol": r(vol),
            "tahmin": r(taban), "tahmin_dusuk": r(max(taban - yay, -30)), "tahmin_yuksek": r(taban + yay)}

def kira_listesi():
    for kod in ("bie_bk", "bie_birimkira"):
        l = get(f"serieList/type=json&code={kod}")
        if isinstance(l, list) and any(str(s.get("SERIE_CODE", "")).startswith("TP.BK.") for s in l):
            print("Kira grubu:", kod)
            return l
    return None

bugun = datetime.date.today()

fl = get("serieList/type=json&code=bie_birimfiyat")
if not isinstance(fl, list):
    print("Fiyat seri listesi alinamadi")
    sys.exit(1)
fs, fiyat = oku(fl, " Konut Birim Fiyatları", 2013)
print("Fiyat serisi:", len(fs), "| veri gelen:", len(fiyat))

iller = {}
try:
    with open("referans.json", encoding="utf-8") as f:
        iller = json.load(f).get("iller", {})
    print("Onceki dosyadan il sayisi:", len(iller))
except Exception:
    pass

for ad, dizi in fiyat.items():
    iller.setdefault(ad, {})
    iller[ad]["fiyat"] = round(dizi[-1][1])
    iller[ad]["donem"] = dizi[-1][0]
    st = istatistik(dizi)
    if st:
        iller[ad].update({k: v for k, v in st.items() if v is not None})

kl = kira_listesi()
if kl:
    ks, kira = oku(kl, " Konut Birim Kiraları", bugun.year - 2)
    print("Kira serisi:", len(ks), "| veri gelen:", len(kira))
    for ad, dizi in kira.items():
        if ad in iller:
            iller[ad]["kira"] = round(dizi[-1][1], 1)
            iller[ad]["kira_donem"] = dizi[-1][0]

# Konut satis adedi (aylik): son 12 ay, onceki 12 aya gore
sl = get("serieList/type=json&code=bie_akonutsat1")
if isinstance(sl, list):
    ss, satis = oku(sl, "_Konut_Toplam Satışlar", bugun.year - 3)
    print("Satis serisi:", len(ss), "| veri gelen:", len(satis))
    for ad, dizi in satis.items():
        if ad in iller and len(dizi) >= 24:
            son12 = sum(v for _, v in dizi[-12:])
            once12 = sum(v for _, v in dizi[-24:-12])
            if once12 > 0:
                iller[ad]["satis_degisim"] = round((son12 / once12 - 1) * 100, 1)
                iller[ad]["satis_12ay"] = round(son12)
else:
    print("Satis verisi alinamadi, atlandi.")

for ad in ("Türkiye", "Zonguldak", "Bartın"):
    print(ad, iller.get(ad))

if len(iller) < 10:
    print("Yeterli veri yok, dosya yazilmadi.")
    sys.exit(1)

cikti = {"kaynak": "TCMB EVDS (TL/m2)", "guncelleme": bugun.isoformat(), "iller": iller}
with open("referans.json", "w", encoding="utf-8") as f:
    json.dump(cikti, f, ensure_ascii=False, indent=1)
print("referans.json yazildi")
