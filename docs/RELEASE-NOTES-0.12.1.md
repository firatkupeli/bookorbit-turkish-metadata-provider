# Künye 0.12.1

- Dosya başına **50 MiB EPUB/KEPUB** yükle, düzenle, kaydet ve Kobo’ya aktar. E-posta ve Kindle ek sınırı **17 MiB**. [Dosya ve ters proxy sınırları](WEB_EDITOR.md#sınırlar)
- **Toplu KEPUB ZIP** ile seçili ve hazır kitapları tek işlemde indir. Her kitabın kapak ve metaveri tercihleri korunur.
- **Alternatif baskı** önerileri, tam ISBN bulunamadığında kitap adı ve yazarla aranır. Başka ISBN’li sonuçlar işaretlenir. Özgün ISBN ve baskı bilgileri, ilgili alanları açıkça seçtiğinde güncellenir. [Toplu indirme ve baskı araması](WORKFLOW-0.12.0.md)

Yerel Docker testinde tam 50 MiB kabul edildi, bir bayt fazlası reddedildi. Büyük EPUB’da kapak değişimi, EPUB 3, onarım ve Kobo aktarımı doğrulandı. 401 otomatik test geçti. NAS kullanıcısı önceki boyut sınırına takılan kitabın 0.12.1 ile yüklendiğini doğruladı.

BookOrbit sağlayıcı bağlantısı ve mevcut e-posta ayarlarıyla güncellenebilir. Yeni ortam değişkeni gerekmez.
