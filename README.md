# Team 9 | Plant Simulation optimizasyonu

Bu proje VS Code'dan Team 9'un Windows 64-bit Plant Simulation 2504 modelini çalıştırır. Ana dosya `team9.py`. Bütün komutlarda parametre sırası **lot, B1, B2, B5, B6**. Sonuç dosyalarındaki PPH bitmiş parça/saat, WIP modelin olay anlarında örneklediği hat içi parça sayısının ortalamasıdır.

## Uygulama

`start_app.bat` dosyasına çift tıkla veya VS Code'da F5'e bas. Tarayıcıda hattı değiştirebileceğin, ayar ölçebileceğin ve dört yöntemle arama yapabileceğin uygulama açılır. Lisans yoksa kayıtlı koşularla çalışır ve bunu ekranda yazar. Ayrıntı: [optimizer_app/README.md](optimizer_app/README.md).

## İlk çalıştırma

1. Arşivi bir klasöre çıkar. [Team9_Task3_Optimized.spp](https://chatgpt.com/library?file_id=libfile_86798d0cab3c8191be50eb2be926f684&account_id=personal) dosyasını indirip `team9.py` ile aynı klasöre koy. Model zaten bilgisayarındaysa aynı dosyayı kullanabilirsin.
2. VS Code'da **File → Open Folder** ile `team9.py` dosyasını içeren klasörü aç. **Terminal → New Terminal** seç. PowerShell'de aşağıdaki komutları kullan. İlk satırda Python 3.13.x görmelisin. Alex'in kurulu 64-bit yorumlayıcısı `$env:LOCALAPPDATA\Programs\Python\Python313\python.exe`. Gerekirse sanal ortamı doğrudan `& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m venv .venv` ile oluştur.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe team9.py sunum
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe team9.py deneme
```

3. Sunum komutu tarihsel ortalamalardan **Exp28**, **27.749 parça/saat**, **95.67 WIP** ve **27.616 parça/saat eşiği** üretir. Bu işlem için Siemens veya ek paket gerekmez. `deneme`, ayrı bir Plant Simulation COM oturumunda gerçek modelin geçici kopyası üzerinde **Exp12 (20, 10, 5, 20, 20)** ve tohum 1 ile bir koşu başlatır. Terminale ölçülen değerler gelir. Tek koşu, sunumdaki 10 koşunun ortalamasından farklı olabilir.

4. VS Code sağ üstündeki ▶ düğmesiyle çalıştırmak istersen **Ctrl + Shift + P → Python: Select Interpreter** ile `.venv\Scripts\python.exe` seç. Komut satırı argümanı verilmeden ▶ ile başlatılırsa varsayılan işlem `sunum` olur.

## Canlı deneyler

| Komutun son kısmı | Yaptığı işlem |
|---|---|
| `team9.py deneme --setting 20 10 5 20 25 --reps 10` | Seçtiğin ayarı 1–10 tohumlarıyla ölçer. |
| `team9.py deneme --setting 20 10 5 20 20 --first-seed 11 --reps 10` | Deney 12'yi daha önce kullanılmayan 11–20 tohumları ile yeniden ölçer. Bulduğun adayı aynı tohumlarla çalıştırarak kıyaslayabilirsin. |
| `team9.py finalistler` | Sunumdaki altı finalisti aynı on tohumla tekrar çalıştırır. En iyi gözlenen ortalama PPH'nin %98'ine ulaşanlar arasından en düşük ortalama WIP'i seçer. |
| `team9.py finalistler --first-seed 21` | Altı eski finalisti ve Exp13 başlangıç ayarını 21–30 tohumlarıyla ölçer. Rapordaki MIP ve PPO önerilerini içermez; onlar için `python -m simopt run` kullan. |
| `python -m simopt run` | Rastgele arama, Bayes optimizasyonu, MIP ve PPO'yu eşit simülasyon bütçesiyle karşılaştırır. Ayrıntı: [simopt/README.md](simopt/README.md). |
| `team9.py mip` | Dersin Gurobi yöntemiyle yeni ayarlar arar. |
| `team9.py mip --solver table` | Aynı doğrusal toplamsal tahmin modelini her karar grubunda en iyi tablo girişini seçerek çözer. Bu seçenek Gurobi kullanmaz. Eşit puanlı önerilerde sonuç sırası farklı olabilir. Bu mod için yalnızca `pywin32` kurmak yeterlidir. |
| `team9.py ppo --budget 64` | PPO ile ayar önerir. Önce aşağıdaki isteğe bağlı kurulumu yap. |

Örneğin asıl Gurobi aramasını başlatmak için:

```powershell
.\.venv\Scripts\python.exe team9.py mip
```

İlk 25 ayar için toplam 250 koşu gerekir. Aramayı kısa bir denemede sınırlamak için `--max-rounds 2` eklenebilir. Bu sayı ilk 25 ayardan sonraki önerileri sınırlar. Gurobi, üretim ve WIP etkilerinin tablodaki tahminlerini toplayarak bir ayar önerir. Simülasyon öneriyi ölçer. Tahmin hatasını başlangıç ayarından farklı olan kararların tablo değerlerine eşit paylaştırırız. Daha önce ölçülen bir ayar tekrar önerilince döngü biter. Raporlanan sonuç, ölçülen adaylar arasında en yüksek puanı elde eden ayardır.

**Arama sınırları.** Lot 5'ten 100'e beşer artar. B1, B2, B5 ve B6 ayrı ayrı 5–25 arasında tam sayıdır. Ders puanı `0.7 × U − 0.3 × W`. Burada `U = mean_PPH / (0.9 × 3600 / 110)`, `W = mean_WIP / (48 + B1 + B2 + B5 + B6 + 4 × lot)`. Deney 28'in B2=2 ve B6=30 değerleri bu aralığın dışındadır. Deney 12 aynı aralıktadır. Karşılaştırmak için Deney 12'yi 10 tohumla ölç ve `course_score` değerini arama sonucuyla yan yana koy.

## Salı günkü PPO uygulaması

```powershell
.\.venv\Scripts\python.exe -m pip install "gymnasium>=0.29,<2" "stable-baselines3>=2.6,<3"
.\.venv\Scripts\python.exe team9.py ppo --budget 64
```

Tek adımlı bir deney tasarımı seçtik. Başlangıç gözlemi sabittir. Ajan bir eylemde beş ayarı seçer, simülasyonun on tekrarından yukarıdaki puanı ödül olarak alır. Eğitimdeki 9 sayısı PPO'nun kendi tohumudur. Simülasyon her aday için aynı 1–10 tohumlarını kullanır. Bu tasarım gün içinde hat çalışırken makinelere komut vermek yerine koşular arasında parametre seçer. 64 seçim küçük bir deneme bütçesidir. Sonuçlar aynı on tohum üzerinde seçilir. Yeni koşullardaki performans için adayları eğitimde kullanılmamış tohumlarla ayrıca sınamak gerekir.

## Çıktılar ve tekrar başlatma

Sonuçlar `sonuclar` klasöründe çalıştırma başına ayrı bir alt klasöre yazılır. `kosular.csv` tohum bazındaki PPH ve WIP'i, `ozet.csv` ayarların ortalamalarını ve hangi ayarın %98 kuralıyla seçileceğini gösterir. MIP modundaki `mip_rounds.csv` her yeni önerinin tahmin ve ölçümünü içerir.

Tamamlanan canlı tekrarlar bir SQLite dosyasına işlenir. Aynı model dosyası, çerçeve, COM sürümü, lisans seçimi ve tohumla tekrar başlatırsan aramalar önceki ölçümleri kullanır. `deneme` her zaman yeni bir canlı koşu yapar. Baştan ölçmek veya başka bir ekibin sonuçlarını ayırmak için `--output yeni_sonuclar` kullan. Simülasyon orijinal modeli kaydetmez. Bir koşudaki hata veya süre aşımı ekrana yazılır ve bu koşuya puan verilmez.

## İlk canlı koşu hata verirse

- Model başka klasördeyse `--model "C:\...\Team9_Task3_Optimized.spp"` ekle. Yazılım açıkken oluşan değişiklikleri kullanacaksan önce istediğin kopyayı kaydet.
- Bağlantı için bilgisayarda Siemens Plant Simulation 2504 ve uygun lisans gerekir. Varsayılan COM kimliği `Tecnomatix.PlantSimulation.RemoteControl.25.4`, lisans seçimi `Student`. Kampüs lisansı farklıysa derste verilen Siemens lisans türünü `--license` ile geçir. COM sınıfı kayıtlı değil veya erişim reddedildi hatasında programın Windows masaüstünde çalışabildiğini ve dersin COM kurulumunu kontrol et.
- Varsayılan model çerçevesi `.Models.Model_Step_opt`. Kopyanda yeniden adlandırıldıysa `--frame ".Models.YeniAd"` ver. Bu çerçevede `BufferData[2,1…4]` sırasıyla B1/B2/B5/B6, `Lotsize`, `EventController`, `PartsPerHour` ve `WIPMean` bulunmalıdır. Koşu 25 simülasyon günü, istatistiklerin başlangıcı 5. gündür. Dosya ders modelindeki warm-up ve EndSim yöntemlerini kullanır.
- Gurobi kurulu fakat lisans başlatılamıyorsa ders için verilen Gurobi erişimini kontrol et. Hemen simülasyon bağlantısını sınamak için `deneme`, tablo yöntemini çalıştırmak için `mip --solver table` kullanabilirsin.

**Kaynaklar.** [Team 9 sunumu, slayt 14–16](https://chatgpt.com/library?file_id=libfile_8cff9b8e4780819198bbba01d94fe8c2&account_id=personal) · [Erdi Daşdemir, MIP Loop, s. 23–32](https://chatgpt.com/library?file_id=libfile_727f49eecb98819192602341d14ad777&account_id=personal) · [Juha Hirvonen, RL uygulaması, PDF s. 39–46](https://chatgpt.com/library?file_id=libfile_940ab65ecfb8819199c6fa99c3dc11d7&account_id=personal).
