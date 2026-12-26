# Künye 0.12.0 — yerel önizleme

- Kitaplar sekmesinde ortak çıktı biçimi: kitap ayarlarını kullan, orijinal biçimleri koru veya Kobo KEPUB. Seçili hazır kitapları tek ZIP indirirken tekli çıktı/metaveri/kapak tercihleri korunur.
- Ortak KEPUB tercihi kaydet/devam et ile geri gelir. Dönüşüm sonrası hatalı dosyalar başarılı çıktı olarak ZIP'e alınmaz.
- Web ISBN aramasında sonuç yoksa ve başlık/yazar varsa olası başka baskılar aranır. ISBN farkı açıkça gösterilir; özgün ISBN ve baskıya bağlı alanlar kullanıcı satırdan seçmedikçe korunur.
- Başka baskı adayları toplu aramada kontrolüne bırakılır. BookOrbit'in mevcut tam ISBN araması, kaynak kimlikleri ve bağlantısı korunur.

401 otomatik test ve fixture tabanlı tarayıcı akışları geçti. Tarayıcıdan indirilen iki KEPUB'da Kobo işaretleri ve özgün görsel baytları doğrulandı; kitap kontrolünde sıfır hata. Başka baskıdan açıklama alınan EPUB'da özgün ISBN ve kapak doğrulandı. Ortak biçim kaydet/yenile/devam et ile döndü; 390 piksel görünümde yatay taşma görülmedi.

Yerel denemeler gerçek SMTP veya canlı kaynak kullanmadı. Goodreads/Amazon sağlayıcısı eklenmedi; kullanıcı bu sürümün kapsamını iki iyileştirmeyle sınırladı. NAS, Azure ve GitHub yayını yapılmadı. [Akış ve sınırlar](WORKFLOW-0.12.0.md).
