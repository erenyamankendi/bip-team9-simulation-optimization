// Every text of the interface: [English, German, Turkish].
export const LANGS = [['en', 'ENG', 'English'], ['de', 'DE', 'Deutsch'], ['tr', 'TR', 'Türkçe']];

const TEXT = {
  tabs: [['Line', 'Measurement', 'Experiments', 'Tables'], ['Linie', 'Messung', 'Experimente', 'Tabellen'], ['Hat', 'Ölçüm', 'Deneyler', 'Tablolar']],
  sections: ['Sections', 'Bereiche', 'Bölümler'],
  language: ['Language', 'Sprache', 'Dil'],
  connected: ['Plant Simulation ready', 'Plant Simulation bereit', 'Plant Simulation hazır'],
  offline: ['Recorded data, Plant Simulation not in use', 'Aufgezeichnete Daten, ohne Plant Simulation', 'Kayıtlı veri, Plant Simulation kullanılmıyor'],
  measured: ['Measured', 'Gemessen', 'Ölçüldü'],
  estimated: ['Estimate, not measured', 'Schätzung, nicht gemessen', 'Tahmin, ölçülmedi'],
  estShort: ['Estimate', 'Schätzung', 'Tahmin'],
  runsN: ['{n} runs', '{n} Läufe', '{n} koşu'],
  full: ['Full screen', 'Vollbild', 'Tam ekran'],
  close: ['Close', 'Schließen', 'Kapat'],
  dec: ['decrease', 'verringern', 'azalt'],
  inc: ['increase', 'erhöhen', 'artır'],
  lot: ['Lot size', 'Losgröße', 'Lot büyüklüğü'],
  setting: ['Setting', 'Einstellung', 'Ayar'],
  score: ['Score', 'Score', 'Puan'],
  seed: ['Seed', 'Seed', 'Tohum'],
  pph: ['Parts / hour', 'Teile / Stunde', 'Parça / saat'],
  wip: ['Mean WIP', 'Mittlerer WIP', 'Ortalama WIP'],
  base: ['Base', 'Ausgangslage', 'Başlangıç'],
  settingOrder: ['Order: lot, B1, B2, B5, B6', 'Reihenfolge: Los, B1, B2, B5, B6', 'Sıra: lot, B1, B2, B5, B6'],

  lineTitle: ['Line settings', 'Linieneinstellung', 'Hat ayarı'],
  lineSub: ['Change the lot size and the four decision buffers right on the line. Output and WIP update at once: measured when the runs exist, otherwise estimated.', 'Ändere die Losgröße und die vier Entscheidungspuffer direkt an der Linie. Ausbringung und WIP folgen sofort: gemessen, wenn Läufe vorliegen, sonst geschätzt.', 'Lot büyüklüğünü ve dört karar tamponunu hattın üzerinde değiştir. Çıktı ve WIP hemen güncellenir: koşu varsa ölçülen, yoksa tahmini değer görünür.'],
  reset: ['Back to base setting', 'Auf Ausgangswerte zurücksetzen', 'Başlangıca dön'],
  goMeasure: ['Measure this setting', 'Diese Einstellung messen', 'Bu ayarı ölç'],
  frame: ['Line, Model_Step_opt', 'Linie, Model_Step_opt', 'Hat, Model_Step_opt'],
  lgDecision: ['Decision variable', 'Entscheidungsvariable', 'Karar değişkeni'],
  lgFixed: ['Buffer that follows the lot size', 'Puffer folgt der Losgröße', 'Lotu izleyen tampon'],
  bottle: ['Bottleneck', 'Engpass', 'Darboğaz'],
  source: ['Source', 'Quelle', 'Kaynak'],
  perLot: ['parts / lot', 'Teile / Los', 'parça / lot'],
  mix: ['Red, green, blue', 'Rot, Grün, Blau', 'Kırmızı, yeşil, mavi'],
  setupNote: ['10 min setup per lot', '10 min Rüsten je Los', 'Lot başına 10 dk hazırlık'],
  output: ['Output', 'Ausgang', 'Çıkış'],
  lineNote: ['All machines have 90% availability and a mean repair time of 15 min. M31–M33 run in parallel and together give 60 s/part. M2 limits the line at 110 s: at most 0.9 × 3600 / 110 = 29.45 parts/hour.', 'Verfügbarkeit aller Maschinen 90 %, mittlere Reparaturzeit 15 min. M31–M33 arbeiten parallel und schaffen zusammen 60 s/Teil. M2 begrenzt die Linie mit 110 s: höchstens 0,9 × 3600 / 110 = 29,45 Teile/Stunde.', 'Tüm makinelerde kullanılabilirlik %90, ortalama onarım süresi 15 dk. M31–M33 paralel çalışır, birlikte 60 s/parça verir. M2 110 s ile hattı sınırlar: en fazla 0.9 × 3600 / 110 = 29.45 parça/saat.'],
  vsBase: ['Base {v}', 'Ausgangslage {v}', 'Başlangıç {v}'],
  modelSays: ['Prediction model: {v} ± {e}', 'Schätzmodell: {v} ± {e}', 'Tahmin modeli: {v} ± {e}'],
  notInModel: ['Not measured. Typical error ± {e}', 'Nicht gemessen. Typischer Fehler ± {e}', 'Ölçülmedi. Tipik hata ± {e}'],
  scoreFormula: ['0.7 × PPH / 29.45 − 0.3 × WIP / 348', '0,7 × PPH / 29,45 − 0,3 × WIP / 348', '0.7 × PPH / 29.45 − 0.3 × WIP / 348'],

  cPareto: ['Output and WIP of {n} measured settings', 'Ausbringung und WIP von {n} gemessenen Einstellungen', 'Ölçülen {n} ayarın çıktısı ve WIP değeri'],
  lgFront: ['Pareto front', 'Pareto-Front', 'Pareto cephesi'],
  lgTested: ['Beaten on both', 'In beidem unterlegen', 'İkisinde de geride'],
  lgCurrent: ['Current setting', 'Aktuelle Einstellung', 'Geçerli ayar'],
  lgCurrentEst: ['Current setting, estimate', 'Aktuelle Einstellung, Schätzung', 'Geçerli ayar, tahmin'],
  paretoNote: ['On the front, more output always costs more WIP. Means over test seeds {a}–{b}. Click a dot to load it.', 'Auf der Front kostet mehr Ausbringung immer mehr WIP. Mittelwerte über Test-Seeds {a}–{b}. Klicke auf einen Punkt, um ihn zu laden.', 'Cephede daha çok çıktı her zaman daha çok WIP demektir. Ortalamalar {a}–{b} test tohumlarından. Yüklemek için bir noktaya tıkla.'],
  wipDef: ['WIP definition', 'WIP-Definition', 'WIP tanımı'],
  wipR3: ['WIP / capacity (README-3)', 'WIP / Kapazität (README-3)', 'WIP / kapasite (README-3)'],
  highest: ['Highest measured score', 'Höchster gemessener Score', 'Ölçülen en yüksek puan'],
  fewRuns: ['Measured, {n} runs, not on all test seeds', 'Gemessen, {n} Läufe, nicht auf allen Test-Seeds', 'Ölçüldü, {n} koşu, test tohumlarının tamamında değil'],
  recWhy: ['First of {n} measured settings: {p} parts/hour, {w} WIP.', 'Platz 1 von {n} gemessenen Einstellungen: {p} Teile/Stunde, {w} WIP.', 'Ölçülen {n} ayar içinde birinci: {p} parça/saat, {w} WIP.'],
  recNote: ['The report recommends {s}, {d} points behind. The winner here was picked on the same seeds that score it, so part of its lead is luck.', 'Der Bericht empfiehlt {s}, {d} Punkte dahinter. Der Sieger wurde auf denselben Seeds gewählt, die ihn bewerten, ein Teil des Vorsprungs ist also Zufall.', 'Raporun önerisi {s}, {d} puan geride. Birinci, puanlandığı tohumlarda seçildiği için farkın bir kısmı şanstır.'],
  load: ['Load on the line', 'Auf die Linie laden', 'Hatta yükle'],
  rank: ['Ranking', 'Rangfolge', 'Sıralama'],
  cEffects: ['What each decision does to the score', 'Wirkung jeder Entscheidung auf den Score', 'Her kararın puana etkisi'],
  effectsNote: ['Estimates: one decision changes, the other four stay as set. Fitted to {r} recorded runs, checked on {h} settings it had not seen.', 'Schätzung: Eine Entscheidung ändert sich, die anderen vier bleiben. Angepasst an {r} aufgezeichnete Läufe, geprüft an {h} unbekannten Einstellungen.', 'Tahmin: Bir karar değişir, diğer dördü sabit kalır. Model {r} kayıtlı koşuyla kuruldu, görmediği {h} ayarda sınandı.'],
  cSeeds: ['Parts / hour per test seed', 'Teile / Stunde je Test-Seed', 'Test tohumu başına parça / saat'],
  seedsEmpty: ['This setting has not been measured on the test seeds. Only the base is shown.', 'Diese Einstellung wurde nicht auf den Test-Seeds gemessen. Nur die Ausgangslage ist zu sehen.', 'Bu ayar test tohumlarında ölçülmedi. Yalnızca başlangıç ayarı görünüyor.'],
  cStates: ['Machine states M4–M6 at the base setting', 'Maschinenzustände M4–M6 in der Ausgangslage', 'Başlangıç ayarında makine durumları, M4–M6'],
  stNames: [['Working', 'Setup', 'Blocked', 'Failed', 'Waiting (empty)'], ['Arbeitet', 'Rüsten', 'Blockiert', 'Störung', 'Wartet (leer)'], ['Çalışıyor', 'Hazırlık', 'Bloke', 'Arıza', 'Boş bekliyor']],
  statesNote: ['One saved run of (50, 10, 10, 10, 10), days 5–25. It does not change with the setting above.', 'Ein gespeicherter Lauf von (50, 10, 10, 10, 10), Tage 5–25. Ändert sich nicht mit der Einstellung oben.', '(50, 10, 10, 10, 10) ayarının kayıtlı tek koşusu, 5–25. günler. Yukarıdaki ayarla değişmez.'],

  mTitle: ['Measure a setting', 'Einstellung messen', 'Ayarı ölç'],
  mSub: ['Runs the Plant Simulation model with one setting over several seeds and shows the mean, the spread and the 95% interval.', 'Führt das Plant-Simulation-Modell mit einer Einstellung über mehrere Seeds aus und zeigt Mittelwert, Streuung und 95-%-Intervall.', 'Plant Simulation modelini bir ayarla birden çok tohumda çalıştırır; ortalamayı, yayılımı ve %95 aralığını gösterir.'],
  mStart: ['Start measurement', 'Messung starten', 'Ölçümü başlat'],
  mSetup: ['Run setup', 'Laufeinstellungen', 'Koşu ayarları'],
  mFirst: ['First seed', 'Erster Seed', 'İlk tohum'],
  mReps: ['Replications', 'Replikationen', 'Tekrar sayısı'],
  mFresh: ['Simulate again even if recorded, and compare', 'Auch vorhandene Läufe neu simulieren und vergleichen', 'Kayıt olsa da yeniden çalıştır ve karşılaştır'],
  mPick: ['Quick picks', 'Schnellauswahl', 'Hızlı seçim'],
  mEdit: ['Edit on Line', 'An der Linie bearbeiten', 'Hatta düzenle'],
  mCI: ['95% interval', '95-%-Intervall', '%95 aralık'],
  mTable: ['Results per seed', 'Ergebnisse je Seed', 'Tohum bazında sonuçlar'],
  mTodo: ['Not measured yet', 'Noch nicht gemessen', 'Henüz ölçülmedi'],
  mEmpty: ['No measured runs for this setting and seed range.', 'Keine gemessenen Läufe für diese Einstellung und diesen Seed-Bereich.', 'Bu ayar ve tohum aralığı için ölçülmüş koşu yok.'],
  mNoLive: ['Recorded runs are shown below. New measurements need Plant Simulation.', 'Unten stehen aufgezeichnete Läufe. Neue Messungen brauchen Plant Simulation.', 'Aşağıda kayıtlı koşular var. Yeni ölçüm için Plant Simulation gerekir.'],
  mSeeds: ['Seeds {a}–{b} are the test seeds: no search has used them.', 'Seeds {a}–{b} sind die Test-Seeds: Keine Suche hat sie verwendet.', '{a}–{b} test tohumlarıdır; hiçbir arama onları kullanmadı.'],
  mModel: ['Run length: 25 days, statistics from day 5', 'Laufzeit: 25 Tage, Statistik ab Tag 5', 'Koşu süresi: 25 gün, istatistik 5. günden itibaren'],
  mDone: ['{n} new runs, {r} from the record.', '{n} neue Läufe, {r} aus der Aufzeichnung.', '{n} yeni koşu, {r} kayıttan.'],
  mSame: ['{a} of {b} repeated runs equal the record exactly.', '{a} von {b} wiederholten Läufen stimmen exakt überein.', 'Tekrarlanan {b} koşunun {a} tanesi kayıtla birebir aynı.'],

  eTitle: ['Find a better setting', 'Bessere Einstellung finden', 'Daha iyi ayar bul'],
  eSub: ['Pick a method and a number of simulation runs. The answer is then tested on ten seeds that the search never saw, next to the base setting.', 'Wähle eine Methode und die Zahl der Simulationsläufe. Die Antwort wird danach auf zehn unbekannten Seeds neben der Ausgangslage getestet.', 'Bir yöntem ve koşu sayısı seç. Bulunan ayar, aramanın hiç görmediği on tohumda başlangıç ayarıyla yan yana sınanır.'],
  eSource: ['Where the runs come from', 'Woher die Läufe kommen', 'Koşular nereden gelsin'],
  srcLive: ['Plant Simulation', 'Plant Simulation', 'Plant Simulation'],
  srcRecorded: ['Recorded runs', 'Aufgezeichnete Läufe', 'Kayıtlı koşular'],
  srcEstimate: ['Estimate', 'Schätzung', 'Tahmin'],
  srcLiveNote: ['Starts the real model. Runs that are already recorded are not simulated twice.', 'Startet das echte Modell. Bereits aufgezeichnete Läufe werden nicht doppelt simuliert.', 'Gerçek modeli çalıştırır. Kayıtlı koşular ikinci kez çalıştırılmaz.'],
  srcRecordedNote: ['The method really runs, on Plant Simulation results from 29 Dec 2026. Only the study configurations are available.', 'Die Methode läuft wirklich, mit Plant-Simulation-Ergebnissen vom 29.12.2026. Nur die Konfigurationen der Studie sind verfügbar.', 'Yöntem gerçekten çalışır, 29 Aralık 2026 tarihli Plant Simulation sonuçlarını kullanır. Yalnızca çalışmadaki yapılandırmalar açıktır.'],
  srcEstimateNote: ['A rehearsal on the prediction model. Every number is an estimate, not a measurement.', 'Eine Probe auf dem Schätzmodell. Jede Zahl ist eine Schätzung, keine Messung.', 'Tahmin modeli üzerinde prova. Bütün sayılar tahmindir, ölçüm değildir.'],
  eMethod: ['Method', 'Methode', 'Yöntem'],
  methods: [{ random: 'Random search', bayes: 'Bayesian optimization', mip: 'MIP loop', ppo: 'PPO' }, { random: 'Zufallssuche', bayes: 'Bayes-Optimierung', mip: 'MIP-Schleife', ppo: 'PPO' }, { random: 'Rastgele arama', bayes: 'Bayes optimizasyonu', mip: 'MIP döngüsü', ppo: 'PPO' }],
  methodNote: [{ random: 'The reference. A clever method has to beat it.', bayes: 'Best with few runs, up to 128.', mip: 'Best mean from 256 runs. Stops by itself near 320.', ppo: 'Reinforcement learning. Needs 128 runs or more.' }, { random: 'Die Referenz, die geschlagen werden muss.', bayes: 'Am besten mit wenigen Läufen, bis 128.', mip: 'Bester Mittelwert ab 256 Läufen. Endet selbst bei etwa 320.', ppo: 'Bestärkendes Lernen. Braucht mindestens 128 Läufe.' }, { random: 'Referans. Akıllı yöntem bunu geçmeli.', bayes: 'Az koşuda en iyisi, 128’e kadar.', mip: '256 koşudan sonra en iyi ortalama. 320 civarında kendisi durur.', ppo: 'Pekiştirmeli öğrenme. En az 128 koşu ister.' }],
  missing: ['Not installed: {v}', 'Nicht installiert: {v}', 'Kurulu değil: {v}'],
  eBudget: ['Simulation runs for the search', 'Simulationsläufe für die Suche', 'Arama için simülasyon koşusu'],
  eRepeat: ['Repeat (sets the random numbers)', 'Wiederholung (bestimmt die Zufallszahlen)', 'Tekrar (rastgele sayıları belirler)'],
  eWeight: ['Weight: output {a}%, WIP {b}%', 'Gewichtung: Ausbringung {a} %, WIP {b} %', 'Ağırlık: çıktı %{a}, WIP %{b}'],
  eAdvanced: ['Method parameters', 'Methodenparameter', 'Yöntem parametreleri'],
  eLocked: ['With recorded runs, weights and parameters are fixed.', 'Mit aufgezeichneten Läufen sind Gewichte und Parameter fest.', 'Kayıtlı koşularda ağırlık ve parametreler sabittir.'],
  params: [{ replications: 'Runs per setting', initial: 'Random runs at the start', candidates: 'Candidates per step', max_rounds: 'Maximum rounds', rollout: 'Runs per update', batch_size: 'Batch size', epochs: 'Epochs', learning_rate: 'Learning rate', entropy: 'Entropy' }, { replications: 'Läufe je Einstellung', initial: 'Zufällige Läufe am Anfang', candidates: 'Kandidaten je Schritt', max_rounds: 'Maximale Runden', rollout: 'Läufe je Update', batch_size: 'Batch-Größe', epochs: 'Epochen', learning_rate: 'Lernrate', entropy: 'Entropie' }, { replications: 'Ayar başına koşu', initial: 'Baştaki rastgele koşu', candidates: 'Adım başına aday', max_rounds: 'En çok tur', rollout: 'Güncelleme başına koşu', batch_size: 'Yığın boyutu', epochs: 'Dönem', learning_rate: 'Öğrenme oranı', entropy: 'Entropi' }],
  eStart: ['Start search', 'Suche starten', 'Aramayı başlat'],
  stop: ['Stop', 'Stoppen', 'Durdur'],
  stopping: ['Stopping after this run', 'Stoppt nach diesem Lauf', 'Bu koşudan sonra duracak'],
  phases: [{ opening: 'Opening the model', search: 'Searching', test: 'Testing the answer on unseen seeds', measure: 'Measuring' }, { opening: 'Modell wird geöffnet', search: 'Suche läuft', test: 'Antwort wird auf unbekannten Seeds getestet', measure: 'Messung läuft' }, { opening: 'Model açılıyor', search: 'Aranıyor', test: 'Bulunan ayar yeni tohumlarda sınanıyor', measure: 'Ölçülüyor' }],
  ofRuns: ['{a} of at most {b} runs', '{a} von höchstens {b} Läufen', '{a} koşu, en çok {b}'],
  eNone: ['No search yet. Pick a method on the left and start.', 'Noch keine Suche. Wähle links eine Methode und starte.', 'Henüz arama yok. Soldan bir yöntem seçip başlat.'],
  eStopped: ['Stopped. The finished runs are kept.', 'Gestoppt. Fertige Läufe bleiben erhalten.', 'Durduruldu. Biten koşular saklandı.'],
  noAnswer: ['The method gave no answer within this budget. Choose more runs.', 'Die Methode gab mit diesem Budget keine Antwort. Wähle mehr Läufe.', 'Yöntem bu bütçede ayar öneremedi. Daha çok koşu seç.'],
  found: ['Found setting', 'Gefundene Einstellung', 'Bulunan ayar'],
  fGain: ['Score above base', 'Score über Ausgangslage', 'Başlangıca göre puan farkı'],
  fUsed: ['Search runs', 'Suchläufe', 'Arama koşusu'],
  fNew: ['Newly simulated', 'Neu simuliert', 'Yeni simüle edilen'],
  testedOn: ['Test seeds {a}–{b}', 'Test-Seeds {a}–{b}', '{a}–{b} test tohumları'],
  cTrace: ['Search progress', 'Verlauf der Suche', 'Aramanın ilerleyişi'],
  lgRun: ['Score of one run', 'Score eines Laufs', 'Tek koşunun puanı'],
  lgAnswer: ['Current answer, mean so far', 'Aktuelle Antwort, bisheriger Mittelwert', 'O anki öneri, o ana kadarki ortalama'],
  lgTest: ['Answer on test seeds', 'Antwort auf Test-Seeds', 'Önerinin test puanı'],
  traceNote: ['The search score of an answer includes luck. Trust the test score.', 'Der Suchscore enthält Glück. Verlässlich ist der Testscore.', 'Aramadaki puan şans içerir. Test puanına güven.'],
  xRuns: ['Simulation runs', 'Simulationsläufe', 'Simülasyon koşusu'],
  history: ['Earlier searches', 'Frühere Suchen', 'Önceki aramalar'],
  cBench: ['Which method is best for how many runs?', 'Welche Methode ist bei wie vielen Läufen am besten?', 'Kaç koşuda hangi yöntem daha iyi?'],
  benchNote: ['Measured, 10 repeats per method, bars show the 95% interval. At 1,024 runs no method differs significantly from random search. Points below the axis are not drawn: MIP at 64 and 128 runs, PPO at 64. The table has them.', 'Gemessen, 10 Wiederholungen je Methode, Balken zeigen das 95-%-Intervall. Bei 1.024 Läufen unterscheidet sich keine Methode signifikant von der Zufallssuche. Punkte unter der Achse fehlen: MIP bei 64 und 128 Läufen, PPO bei 64. Sie stehen in der Tabelle.', 'Ölçüm, yöntem başına 10 tekrar, çubuklar %95 aralığı gösterir. 1.024 koşuda hiçbir yöntem rastgele aramadan anlamlı biçimde ayrılmıyor. Eksenin altında kalan noktalar çizilmedi: 64 ve 128 koşuda MIP, 64 koşuda PPO. Değerleri tabloda.'],

  tTitle: ['Tables', 'Tabellen', 'Tablolar'],
  tSub: ['Click a column header to sort.', 'Klicke auf eine Spaltenüberschrift zum Sortieren.', 'Sıralamak için sütun başlığına tıkla.'],
  tExport: ['Export CSV', 'Als CSV exportieren', 'CSV olarak indir'],
  tbTabs: [['Measured settings', 'Runs of the current setting', 'Searches', 'Method comparison'], ['Gemessene Einstellungen', 'Läufe der aktuellen Einstellung', 'Suchen', 'Methodenvergleich'], ['Ölçülen ayarlar', 'Geçerli ayarın koşuları', 'Aramalar', 'Yöntem karşılaştırması']],
  tbNotes: [['The 98% rule keeps the settings that reach 98% of the best output and picks the one with the lowest WIP.', 'Every measured run of the setting on the Line tab.', 'Searches started in this app. An estimate is never a measurement.', 'The committed study of 29 Dec 2026. p is Holm-corrected, against random search.'], ['Die 98-%-Regel behält Einstellungen mit 98 % der besten Ausbringung und wählt die mit dem niedrigsten WIP.', 'Alle gemessenen Läufe der Einstellung im Reiter Linie.', 'In dieser App gestartete Suchen. Eine Schätzung ist keine Messung.', 'Die Studie vom 29.12.2026. p ist Holm-korrigiert, gegen die Zufallssuche.'], ['%98 kuralı, en iyi çıktının %98’ine ulaşan ayarları tutar ve en düşük WIP’li olanı seçer.', 'Hat sekmesindeki ayarın ölçülen bütün koşuları.', 'Bu uygulamada başlatılan aramalar. Tahmin, ölçüm sayılmaz.', '29 Aralık 2026 çalışması. p değeri Holm düzeltmeli, rastgele aramaya karşı.']],
  rule98: ['98% rule', '98-%-Regel', '%98 kuralı'],
  yes: ['Yes', 'Ja', 'Evet'], no: ['No', 'Nein', 'Hayır'], pick: ['Pick', 'Auswahl', 'Seçilen'],
  front: ['On the front', 'Auf der Front', 'Cephede'],
  started: ['Started', 'Gestartet', 'Başlangıç zamanı'],
  low: ['Low', 'Unten', 'Alt'], high: ['High', 'Oben', 'Üst'],
  vsRandom: ['Minus random', 'Minus Zufall', 'Rastgeleden fark'],
  rows: ['{n} rows', '{n} Zeilen', '{n} satır'],

  errors: [{
    not_windows: 'Plant Simulation runs on Windows only.', no_pywin32: 'The Python package pywin32 is missing.', no_model: 'Put exactly one .spp model file in BIP-Repos-Student/model and restart the app.',
    busy: 'Another job is still running.', MissingRunError: 'This search needs a run that is not in the record.', PlantSimulationError: 'Plant Simulation gave an unexpected answer.',
    com_error: 'Plant Simulation could not be started. Check that it is installed and its licence is valid.', missing_package: 'A Python package is missing.', offline: 'The app was closed. Start it again and reload this page.', other: 'The job failed.', bad_parameter: 'A parameter is out of range.',
  }, {
    not_windows: 'Plant Simulation läuft nur unter Windows.', no_pywin32: 'Das Python-Paket pywin32 fehlt.', no_model: 'Lege genau eine .spp-Datei in BIP-Repos-Student/model und starte die App neu.',
    busy: 'Ein anderer Auftrag läuft noch.', MissingRunError: 'Diese Suche braucht einen Lauf, der nicht aufgezeichnet ist.', PlantSimulationError: 'Plant Simulation gab eine unerwartete Antwort.',
    com_error: 'Plant Simulation konnte nicht gestartet werden. Prüfe Installation und Lizenz.', missing_package: 'Ein Python-Paket fehlt.', offline: 'Die App wurde beendet. Starte sie neu und lade diese Seite.', other: 'Der Auftrag ist fehlgeschlagen.', bad_parameter: 'Ein Parameter liegt außerhalb des Bereichs.',
  }, {
    not_windows: 'Plant Simulation yalnızca Windows’ta çalışır.', no_pywin32: 'pywin32 Python paketi eksik.', no_model: 'BIP-Repos-Student/model klasörüne tek bir .spp dosyası koy ve uygulamayı yeniden başlat.',
    busy: 'Başka bir iş hâlâ çalışıyor.', MissingRunError: 'Bu arama kayıtta olmayan bir koşuya ihtiyaç duydu.', PlantSimulationError: 'Plant Simulation beklenmeyen bir yanıt verdi.',
    com_error: 'Plant Simulation başlatılamadı. Kurulumunu ve lisansını kontrol et.', missing_package: 'Bir Python paketi eksik.', offline: 'Uygulama kapanmış. Yeniden başlatıp bu sayfayı yenile.', other: 'İş başarısız oldu.', bad_parameter: 'Bir parametre aralık dışında.',
  }],
};

export function translator(lang) {
  const index = LANGS.findIndex(([code]) => code === lang);
  const t = (key, values = {}) => {
    const text = TEXT[key][index];
    return typeof text === 'string' ? text.replace(/\{(\w+)\}/g, (_, name) => values[name]) : text;
  };
  t.number = (value, digits) => {
    if (value === null || value === undefined || !Number.isFinite(value)) return '—';
    const text = value.toFixed(digits).replace('-', '−');
    return lang === 'de' ? text.replace('.', ',') : text;
  };
  t.signed = (value, digits) => (value > 0 ? '+' : '') + t.number(value, digits);
  t.error = (error) => {
    const known = TEXT.errors[index];
    return (known[error.code] || known.other) + (known[error.code] && !['PlantSimulationError', 'missing_package', 'bad_parameter'].includes(error.code) ? '' : ` ${error.detail || ''}`);
  };
  return t;
}

export { TEXT };
