# 0.9.0 toplu düzenleme

NAS kabulü kullanıcı tarafından başarılı bildirildi. 0.9.0 genel imajı, etiketin Publish container işlemi tamamlandıktan sonra kullanılabilir.

## Kitapları birlikte düzenleme

1. EPUB veya KEPUB seçerken birden fazla dosya seç. Sonradan listeye kitap da ekleyebilirsin. Dosya başına sınır 25 MiB.
2. Kitaplarım listesinden işlenecek kitapları ve Uygulanacak alanlar bölümünden ortak alanları seç.
3. Seçilenlerin bilgilerini bul düğmesine bas. İstekler sırayla yapılır. Durdur, devam eden istek tamamlanınca işlemi keser.
4. Tam ISBN eşleşmesi tek sonuçsa seçilen bilgiler uygulanır ve dosya denetlenir. Diğer sonuçlar otomatik seçilmez. Kontrol et işaretli kitabı açıp baskısını seç veya elle düzenle.
5. Kapaklar başlangıçta korunur. Tümünü kullan düğmesi de kapak tercihini değiştirmez. Kaynak kapaklarını da kullan seçeneği veya kitabın Koru/Kullan düğmeleriyle açıkça seçebilirsin.
6. Her kitabın bilgileri, kapak tercihi ve indirme biçimi kendi kaydında kalır. Uygula ve sıradaki düğmesi mevcut kitabı hazırlayıp sıradakine geçer.
7. Hazır olanları ZIP indir, seçilmiş ve hazır durumdaki kitapları tek arşivde toplar. Aynı adlı dosyalara numara eklenir. Kontrol bekleyenler listede kalır.

Kuyruk bu tarayıcı sekmesinin belleğindedir. Sayfayı yenilemek veya kapatmak kuyruğu temizler. Orijinal dosyalar değişmez. Büyük listeleri bellek kullanımına göre küçük gruplar hâlinde işlemek daha uygundur.

## Düzenle ve Gönder

Düzenle sekmesi karşılaştırmayı, Gönder sekmesi seçili kitabın aktarımını gösterir. Gönder altında Kobo, E-posta ve Kindle hedeflerinden birini seç.

E-posta doğrulama kodu yalnız seçili dosya ve hedef içindir. Başka kitaba veya hedefe geçince yeni kod gerekir. Toplu e-posta gönderimi eklenmedi. ZIP indirme bütün hazır kitapları kapsar; gönderim seçili kitabı kapsar.

## Önizlemenin kapsamı

Deneme arayüzü sentetik kitaplar, kaynak yanıtları ve test posta kutusu kullanır. Gerçek SMTP veya canlı kaynak erişimini kanıtlamaz. Kullanıcı NAS kabul testini başarılı bildirdi. Docker imajı yayını ayrıca doğrulanır.

Mevcut Compose, ağ, sabit IP, Gmail `.env` dosyası ve BookOrbit sağlayıcı adresi korunmalıdır. Bu özellikler için yeni ortam değişkeni gerekmez. Sağlayıcı anahtarı `turkish-metadata`, servis portu `8080` olarak kalır.
