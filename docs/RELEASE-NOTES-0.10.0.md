# v0.10.0 — Künye, üç sekmeli atölye

Kitaplar, Düzenle ve Gönder artık ayrı sekmelerde. Kitap listesi tam genişlikte gösteriliyor; seçili kitabın adı ve kapağı ortak üst şeritte görünür.

- **Kitaplar:** EPUB/KEPUB yükleme, geniş kitap listesi, toplu kaynak araması, ortak alan seçimi ve hazır kitapları ZIP indirme.
- **Düzenle:** Seçili kitabın baskı araması ve Koru/Kullan karşılaştırması. Listeden bir kitabı açmak bu sekmeye geçirir.
- **Gönder:** Seçili kitap için Kobo, E-posta ve Kindle hedefleri.
- Önceki/sonraki kitap düğmeleriyle ilerlerken her kitabın düzenlemesi, kapak tercihi ve çıktı biçimi korunur.
- Seçili-kitap şeridi uygulanacak başlık ve kapak seçimini yansıtır; yazar ve dosya adını da gösterir.
- Kitap listesinde ayrı iç kaydırma kaldırıldı. Dar ekranda ve büyük yazıda üç sekmeli düzen kullanılabilir.
- Klavyeyle sekmeler arasında gezinme desteklenir. Dosya açılmadan Düzenle ve Gönder pasiftir.
- Üç üst sekme arasında gezinmek bekleyen e-posta kodunu silmez. Başka dosya veya hedef için yeni kod gerekir.

Kapaklar başlangıçta korunur. Yalnız tek tam ISBN eşleşmesi otomatik uygulanır; belirsiz baskılar kontrol için bırakılır. Gönderim seçili kitap içindir, toplu e-posta gönderimi eklenmedi.

365 yerel otomatik test geçti. Kullanıcı NAS testini başarılı bildirdi. Çalışma kodu kabul edilen NAS paketiyle aynıdır. Son GitHub commit'inin Tests çalışması, etiketin Publish container işlemi ve imajın oturumsuz indirilmesi yayın sırasında ayrıca doğrulanacak.

Mevcut ağ, IP, Gmail `.env` ayarları ve BookOrbit sağlayıcı adresi korunur. Yeni ortam değişkeni gerekmez. Mevcut Dependabot GitHub Actions güncellemeleri korundu.

Kuyruk açık tarayıcı sekmesinin belleğindedir; sayfayı yenilemek veya kapatmak kuyruğu temizler. Kaynak erişimi sunucunun çıkış IP'sine göre değişebilir. Fiziksel Kindle ve ARM64 cihaz kabulü bağımsız olarak doğrulanmadı.

[Kurulum](../README.md) · [Üç sekmeli kullanım](THREE-TABS-0.10.0.md)
