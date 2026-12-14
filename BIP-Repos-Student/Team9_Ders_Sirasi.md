# Team 9 · COM, PPO ve MIP

PowerShell’i `BIPREAL\BIP-Repos-Student` içinde aç. `Team9_Ders_Sirasi.pyz` dosyasını tam yoluyla çalıştır. Betik, ders klasöründeki doğrulanmış modeli ve hocanın simülasyon kodunu kullanır. Başka bir bilgisayarda önce öğrenci reposunu, Plant Simulation'ı ve projede istenen Python paketlerini kurmak gerekir.

```powershell
& .\.venv\Scripts\python.exe "$env:USERPROFILE\Documents\Codex\2026-11-30\new-chat-6\outputs\Team9_Ders_Sirasi.pyz"
```

İlk aşama zaten geçtiği için bu komut **PPO → doğrulama → MIP** sırasıyla ilerler. Aşamaları derste ayrı çalıştırmak için komutun sonuna `--phase rl` veya `--phase mip` eklenebilir. `--phase setup` yalnızca ders dosyalarını hazırlar. `--phase com` hocanın iki ayarlı testini tekrarlar. Kullanılacak Python’u paket başlangıçta kontrol eder ve ekrana yazar. İki optimizasyon ayarı proje klasörüne yerleştirilir. Değişen dosyaların önceki sürümleri `results/team9_course/originals` altında saklanır.

## 1 · Python bir üretim deneyini yönetebiliyor mu?

30 Kasım’da paylaşılan iki gerçek sonuçtan ikisi de `seed=1` ile geçti. Girdi sırası her zaman lot, B1, B2, B5, B6.

| Ayar | Üretim, parça/saat | Ortalama WIP, parça | Normalize üretim U | Normalize WIP W |
|---|---:|---:|---:|---:|
| (50, 10, 10, 10, 10) | 23,8965 | 144,4551 | 0,811300 | 0,501580 |
| (25, 15, 15, 15, 15) | 28,2441 | 103,6744 | 0,958904 | 0,498435 |

Python seed’i ayarlar, modeli sıfırlar, `Callback` beş girdiyi uygular, `StartRunFF` üretimi başlatır, `SendState` ölçümleri döndürür. İkinci koşunun beş ayarının doğru dönmesi, ilk koşudan sonra ayarların gerçekten değiştiğini doğrular.

## 2 · PPO neyi öğreniyor?

Bir eylem tüm hattın lot ve dört tampon kapasitesini seçer. Bir bölüm bir simülasyon koşusudur. Her iki senaryoda lot 10–50 arasında 5’er artar, dört tamponun her biri 5–25 arasında tam sayı alır. Bu, 9 × 21⁴ = 1.750.329 adaydır.

| Senaryo | Ödül | İlk gerçek COM ayarının ödülü | İkinci gerçek COM ayarının ödülü |
|---|---|---:|---:|
| Üretim öncelikli (`stan`) | 0,70 × U − 0,30 × W | 0,417436 | 0,521703 |
| WIP öncelikli (`rev`) | 0,30 × U − 0,70 × W | −0,107716 | −0,061233 |

Her iki satırda da daha büyük ödül daha iyidir. Bu iki nokta, PPO eğitiminin değerlendireceği ödülleri gösterir. En iyi ayarı, koşu çıktıları belirler. Normalize WIP, o ayardaki toplam kapasiteye göre doluluk oranıdır. Ödüldeki iyileşmeyi yorumlarken ham WIP'i de karşılaştır.

Her senaryoda varsayılan bütçe en çok 160 eğitim koşusu. PPO 16 gözlem toplar, 8’lik gruplarla öğrenir. Eğitimin rastgelelik tohumu 1, simülasyonun eğitim tohumları 1–10. Seçilen ayarlar, başlangıç modeli ve ortak kıyas ayarı, eğitimden ayrı 11–20 tohumlarıyla yeniden çalıştırılır. `results/rl_agent/team9` altında eğitim günlükleri, TensorBoard kayıtları, Excel sonuçları, doğrulama ve `report_seed1.md` bulunur. Rapordaki grafikleri ve eşleştirilmiş farkları birlikte oku. Canlı animasyondaki kuyruk ve blokaj gözlemlerini yalnızca fabrikayı model üzerinde izlediysen ekle.

TensorBoard’u ikinci bir terminalde açmak için bu bilgisayarda kurulu Python’u kullanabilirsin:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m tensorboard.main --logdir .\results\rl_agent\team9
```

Tarayıcıda `http://localhost:6006` adresini aç. İlk eğitim bloğu tamamlandığında metrikler görünmeye başlar.

## 3 · MIP ilk tahminini nasıl düzeltir?

1. Başlangıç `(50,10,10,10,10)`. Yalnızca lotu değiştiren dört ayar ve dört tamponun her biri için dört kapasite değişimi eklenir. Böylece **1 + 4 + 4 × 4 = 21 ayar**, on tohumla **210 başlangıç koşusu** oluşur.
2. Gurobi ölçümlere dayalı tablolardan bir lot ve her tampon için bir kapasite seçer. Tahmin edilen skor 0,70 × U − 0,30 × W’dir. Modelde 9 lot seçeneği ve 4 × 21 tampon seçeneği, toplam 93 ikili değişken vardır.
3. Öneri Plant Simulation’da ölçülür. Tahmin ve ölçüm arasındaki U ve W farkları, dersin eşit paylaştırma kuralıyla ilgili tablo hücrelerine işlenir. İki ders turunun önerileri, eski/yeni hücreler ve kontrol toplamları ayrı tutulur. Önceki ayar yeniden önerilirse döngünün durma koşulunu incele.
4. Otomatik döngü başlangıç tablolarından başlar. Paylaşılan sonuç deposunda aynı model ve seed’ler için zaten ölçülmüş ayarları tekrar kullanır. En yüksek **ölçülmüş** skoru, ilk tablolardaki tahminden ayrı oku.

Çıktılar `results/mip_loop/run1/activity_*` klasörüne gelir. `answer_book.xlsx` içindeki Q1–Q15, iki düzeltme turu ve tahmin–ölçüm grafiği kursun gerçek koşularından oluşturulur. Repo köküne hocanın `answer_book.xlsx` şablonu konursa onun kopyası doldurulur. Ders klasörüyle dağıtılan ZIP’te şablon bulunmadığı için aksi durumda aynı gerekli sayfalar oluşturulur. Ders iki turdan önce durursa mevcut ölçümler ve durma nedeni kaydedilir.
