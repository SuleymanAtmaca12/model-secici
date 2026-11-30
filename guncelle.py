"""Katalog güncelleyici: Hugging Face'teki güvenilir üreticilerin popüler modellerini
models.json'a ekler. Elle yazılmış kayıtlara dokunmaz, sadece yeni modelleri ekler.

Çalıştır:  python guncelle.py           (gerçek güncelleme)
           python guncelle.py --dene    (dosyaya yazmadan ne ekleneceğini gösterir)
"""
import datetime as dt
import json
import math
import os
import re
import shutil
import sys
import urllib.request

KLASOR = os.path.dirname(os.path.abspath(__file__))
KATALOG = os.path.join(KLASOR, "models.json")
LOG = os.path.join(KLASOR, "guncelle.log")
API = "https://huggingface.co/api/models"

# Sadece bu üreticilerin modelleri eklenir (kopya / çöp repoları elemek için)
GUVENILIR = {
    "Qwen", "meta-llama", "google", "mistralai", "microsoft", "deepseek-ai", "BAAI",
    "openai", "nomic-ai", "black-forest-labs", "stabilityai", "mixedbread-ai",
    "Snowflake", "ibm-granite", "HuggingFaceTB", "nvidia", "jinaai", "allenai",
    "CohereLabs", "moonshotai", "zai-org", "openbmb",
}
# Hugging Face görev etiketi -> katalog alanı
GOREVLER = {
    "text-generation": None,  # isimden sohbet / kod / akil olarak ayrılır
    "image-text-to-text": "gorsel_anlama",
    "feature-extraction": "embedding",
    "sentence-similarity": "embedding",
    "text-ranking": "reranker",
    "automatic-speech-recognition": "ses",
    "text-to-image": "gorsel_uretim",
}
ATLA = re.compile(r"gguf|awq|gptq|fp8|int4|int8|bnb|4bit|8bit|mlx|onnx|-base$|base-|guard|reward|-prm", re.I)
ALAN_BASINA_YENI = 5     # bir çalıştırmada her alana en fazla bu kadar yeni model
YENI_GUN = 30            # "Yeni" rozeti kaç gün kalsın


def log(mesaj):
    satir = f"[{dt.datetime.now():%Y-%m-%d %H:%M}] {mesaj}"
    print(satir)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(satir + "\n")


def getir(gorev):
    url = (f"{API}?pipeline_tag={gorev}&sort=downloads&limit=300"
           "&expand[]=safetensors&expand[]=downloads&expand[]=createdAt")
    istek = urllib.request.Request(url, headers={"User-Agent": "model-secici-updater"})
    with urllib.request.urlopen(istek, timeout=30) as r:
        return json.load(r)


def anahtar(ad):
    ad = ad.split("/")[-1].lower().replace("instruct", "").replace("-it", "")
    return re.sub(r"[^a-z0-9]", "", ad)


def alan_bul(model_id, gorev):
    if GOREVLER[gorev]:
        return GOREVLER[gorev]
    ad = model_id.lower()
    if "coder" in ad or "codestral" in ad or "code" in ad.split("/")[-1]:
        return "kod"
    if re.search(r"r1|qwq|reason|think|magistral", ad):
        return "akil"
    return "sohbet"


def kayit_olustur(m, alan):
    params = (m.get("safetensors") or {}).get("total")
    if not params:
        return None
    b = params / 1e9
    # Metin modelleri Q4 (~0,6 GB / milyar parametre), diğerleri FP16 (~2 GB / milyar)
    boyut = b * 0.6 + 0.3 if alan in ("sohbet", "kod", "akil", "gorsel_anlama") else b * 2
    if boyut > 300:      # yerelde çalıştırılamayacak dev modeller
        return None
    indirme = m.get("downloads", 0)
    # Otomatik kalite tahmini: büyüklük + popülerlik. Elle düzeltilmesi önerilir.
    kalite = 45 + 9 * math.log10(b * 10 + 1) + 2.5 * math.log10(indirme + 1)
    uretici, isim = m["id"].split("/", 1)
    tarih = (m.get("createdAt") or "")[:10]
    return {
        "ad": isim.replace("-", " "),
        "alan": alan,
        "parametre": f"{b:.1f}B" if b >= 1 else f"{params / 1e6:.0f}M",
        "boyut_gb": round(boyut, 1),
        "kalite": int(max(40, min(88, kalite))),
        "turkce": "?",
        "lisans": "Model sayfasına bakın",
        "komut": f"HF: {m['id']}",
        "aciklama": (f"{uretici} tarafından {tarih} tarihinde yayınlandı; Hugging Face'te "
                     f"{indirme:,} indirme. Otomatik eklendi — kalite puanı tahminidir.").replace(",", "."),
        "hf_id": m["id"],
        "indirme": indirme,
        "otomatik": True,
        "eklenme": dt.date.today().isoformat(),
    }


def main():
    dene = "--dene" in sys.argv
    with open(KATALOG, encoding="utf-8") as f:
        katalog = json.load(f)
    mevcut = {anahtar(m.get("hf_id") or m["ad"]) for m in katalog["modeller"]}
    hf_index = {m["hf_id"]: m for m in katalog["modeller"] if m.get("hf_id")}

    eklenen, guncellenen = [], 0
    sayac = {}
    for gorev in GOREVLER:
        try:
            sonuc = getir(gorev)
        except Exception as e:  # ağ hatası bir görevi durdursun, hepsini değil
            log(f"UYARI: {gorev} alınamadı: {e}")
            continue
        for m in sonuc:
            mid = m["id"]
            if mid.split("/")[0] not in GUVENILIR or ATLA.search(mid):
                continue
            if mid in hf_index:                      # bilinen otomatik kayıt: indirme sayısını tazele
                hf_index[mid]["indirme"] = m.get("downloads", 0)
                guncellenen += 1
                continue
            if anahtar(mid) in mevcut:
                continue
            alan = alan_bul(mid, gorev)
            if sayac.get(alan, 0) >= ALAN_BASINA_YENI:
                continue
            kayit = kayit_olustur(m, alan)
            if not kayit:
                continue
            katalog["modeller"].append(kayit)
            mevcut.add(anahtar(mid))
            sayac[alan] = sayac.get(alan, 0) + 1
            eklenen.append(f"{alan}: {mid}")

    bugun = dt.date.today()
    for m in katalog["modeller"]:
        if m.get("eklenme"):
            m["yeni"] = (bugun - dt.date.fromisoformat(m["eklenme"])).days <= YENI_GUN

    katalog["son_guncelleme"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    katalog["katalog_tarihi"] = bugun.strftime("%Y-%m")

    if dene:
        print(f"[DENEME] {len(eklenen)} model eklenecekti:")
        for e in eklenen:
            print("  +", e)
        return
    shutil.copyfile(KATALOG, KATALOG + ".bak")     # her ihtimale karşı yedek
    with open(KATALOG, "w", encoding="utf-8") as f:
        json.dump(katalog, f, ensure_ascii=False, indent=1)
    log(f"Tamamlandı: {len(eklenen)} yeni model, {guncellenen} kayıt tazelendi, "
        f"toplam {len(katalog['modeller'])} model.")
    for e in eklenen:
        log("  + " + e)


if __name__ == "__main__":
    main()
