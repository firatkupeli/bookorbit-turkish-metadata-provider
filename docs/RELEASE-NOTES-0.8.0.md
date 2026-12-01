# v0.8.0 — Künye, otomatik kaynak seçimi

Otomatik arama önce Kitapyurdu’nu dener. Kaynak yanıt vermezse veya eşleşme
bulunamazsa Kitapseç’e geçer. Sonuçta kaynak ve varsa ISBN eşleşmesi gösterilir.
İki kaynaktan da sonuç alınamazsa “Elle düzenlemeye devam et” ile açık kitaba
devam edebilirsin. Arama sırasında elle yaptığın düzenlemeler korunur.

- Babil web kaynaklarından ve BookOrbit’in birleşik aramasından kaldırıldı.
- İndirilen dosya, yüklenen adını koruyarak bir kez `-kunye` eki alır.
  EPUB örneği `Sessiz Hasta-kunye.epub`, Kobo örneği
  `Sessiz Hasta-kunye.kepub.epub`.
- Uyarılar ve gönderim bildirimleri kapatılabilen balonlarda gösterilir.
- Okuyucuna gönder bölümündeki boşluk azaltıldı. Kobo ve e-posta başlıkları
  masaüstünde aynı hizadan başlar. Mobilde tek sütun kullanılır.
- Türkçe ve İngilizce README hazır imajla tek komutluk kurulumla başlar.
  Genel Compose şablonları sürümlenmiş GHCR imajını kullanır.

363 otomatik test geçti. Kullanıcı NAS kabul testlerini başarılı bildirdi.
Yayın paketinin çalışma kodu bu NAS paketindekiyle aynıdır. GitHub testleri,
Publish container ve 0.8.0 imajının oturumsuz indirilmesi yayın sırasında
ayrıca doğrulanacaktır.

BookOrbit sağlayıcı anahtarı `turkish-metadata` ve mevcut API adresleri
kullanılmaya devam eder. Var olan kurulumda kendi ağ, IP, SMTP ve özel
`.env` ayarlarını kullan. Gmail için yeni ortam değişkeni gerekmiyor.

Kaynak erişimi sunucunun çıkış IP’sine göre değişebilir. Gerçek Kindle cihazı
üzerinde teslim ve fiziksel ARM64 çalışması ayrıca doğrulanacak.
[Kurulum](../README.md)
