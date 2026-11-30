# 🧠 Model Seçici

Bilgisayarına uygun yerel AI modellerini bulur. Ekran kartını, VRAM, RAM ve boş disk alanını seç; modeller alanlarına göre (sohbet, kod, akıl yürütme, görsel, embedding, reranker, ses, görsel üretimi) sıralansın. Yükseltme senaryolarında hangi modellerin açılacağını ve hızlanacağını gösterir.

## Kullanım

**Canlı sürüm:** GitHub Pages üzerinden (donanım listeden seçilir).

**Yerel sürüm** (donanımı otomatik algılar):
```bash
python app.py
# http://localhost:8765
```

## Dosyalar
| Dosya | Görev |
|---|---|
| `index.html` | Arayüz |
| `models.json` | Model kataloğu |
| `app.py` | Yerel sunucu + donanım algılama (sadece Python standart kütüphanesi) |
| `guncelle.py` | Kataloğu Hugging Face'ten günceller (`--dene` ile önce önizleme) |
| `.github/workflows/guncelle.yml` | Her pazartesi kataloğu güncelleyip siteyi yayınlar |

## Notlar
- Boyutlar Q4 (4-bit) sıkıştırma içindir; uygunluk hesabı yaklaşıktır.
- Otomatik eklenen modellerin kalite puanı tahminidir (`"otomatik": true`).
