# v0.9.0 — Künye, toplu kitap düzenleme

Birden fazla EPUB veya KEPUB yükle, bilgileri sırayla bul ve hazır kitapları tek ZIP olarak indir. Kapaklar başlangıçta korunur.

- Düzenle/Gönder sekmeleri karşılaştırmayı ve aktarımı ayırır. Gönder altında Kobo, E-posta ve Kindle hedefleri ayrı görünür.
- Her kitabın düzenlemeleri, kapak tercihi ve indirme biçimi kitaplar arasında geçiş yaparken saklanır.
- Yalnız tek tam ISBN eşleşmesi otomatik uygulanır. Belirsiz baskılar kontrol için bırakılır; sonuç bulunamayan kitaplar elle düzenlenebilir.
- Uygulanacak alanlar ortak seçiminden toplu değişecek bilgileri seçebilirsin. Tümünü kullan da kapak tercihini değiştirmez.
- Uygula ve sıradaki mevcut kitabı hazırlayıp sıradakine geçer. Hazır olanları ZIP indir seçilmiş hazır kitapları paketler; aynı adlı dosyalar numaralandırılır.
- Açılamayan bir dosya diğerlerini durdurmaz. İlerleme, durdurma ve istek sınırına göre bekleme bulunur.
- Mevcut beş Dependabot GitHub Actions güncellemesi korundu.

365 yerel otomatik test geçti. Kullanıcı NAS testini başarılı bildirdi. Çalışma kodu kabul edilen NAS paketiyle aynıdır. Son GitHub commit'inin Tests çalışması, etiketin Publish container işlemi ve imajın oturumsuz çekimi yayın sırasında ayrıca kontrol edilecektir.

Kuyruk açık tarayıcı sekmesinin belleğindedir; sayfayı yenilemek veya kapatmak kuyruğu temizler. Büyük listeleri küçük gruplarla işlemek bellek kullanımını azaltır. Gönderim seçili kitap içindir; her kitap için ayrı e-posta kodu gerekir.

Mevcut ağ, IP, Gmail `.env` ayarları ve BookOrbit sağlayıcı adresi korunur. Yeni ortam değişkeni gerekmez. Kaynak sitelere erişim sunucunun çıkış IP'sine göre değişebilir. Fiziksel Kindle ve ARM64 cihaz teslimi bağımsız olarak doğrulanmadı.

[Kurulum](../README.md) · [Toplu düzenleme rehberi](BATCH-0.9.0.md)
