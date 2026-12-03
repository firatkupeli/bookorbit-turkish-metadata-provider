# Künye 0.11.1 — önizleme

Bu sürüm, 0.11.0 üzerine üç değişiklik ekler. İptal edilen toplu arama / ZIP hata bildirimi bu sürümün kapsamına alınmadı. Mevcut ağ, IP, Gmail ve BookOrbit sağlayıcı bağlantısı değiştirilmedi.

## Etiketler / Konular

Düzenle → Tüm alanlar altında kitabın mevcut etiketlerini görebilirsin. **Yeni etiket** kutusuna yazıp Enter'a bas veya **Etiket ekle** seç. Çarpı düğmesiyle tek tek kaldır. Boş ve yinelenen yeni etiketler temizlenir; en fazla 200 etiket, her biri en fazla 300 karakter olabilir.

Etiketlerde **Koru**, dosyanın özgün etiketlerini ve bunlara bağlı ayrıntıları korur. **Kullan**, düzenlediğin listeyi yeni dosyaya yazar. Listenin tamamını silip Kullan seçmek etiketleri temizler. EPUB 2, EPUB 3 ve KEPUB çıktısı desteklenir. Kitaplar arası geçiş, çalışmayı kaydet/devam et ve toplu Yalnız boş alanları doldur bu alanı da kapsar. Dolu veya elle düzenlenmiş/temizlenmiş etiketler boş alan doldurma sırasında değiştirilmez.

Bu sürümde Kitapyurdu/Kitapseç adaptörlerine yeni bir otomatik etiket toplama özelliği eklenmedi. Dosyadaki etiketler okunur ve elle düzenlenir; kaynakta sunulmayan etiketler tahmin edilmez. BookOrbit sağlayıcı sözleşmesi korunur.

Teknik eşleme: etiketler OPF metaverisindeki tekrarlanabilir dc:subject öğelerinden okunur ve oraya yazılır. Korunan öğelerin kimlikleri, dil/otorite ayrıntıları tutulur; silinen etiketin ilişkili metaverisi temizlenir. [EPUB metaverisi standardı](https://www.w3.org/TR/epub-33/#sec-opf-dcsubject).

## Daha kısa karşılaştırma

Baskı seçilince **Farklı alanlar** açılır. Aynı bilgiler ve iki tarafta da boş olan satırlar gizlenir. Mevcut alan boş, kaynak doluysa satır görünür kalır. Fark yoksa kısa bir açıklama ve **Tüm alanları göster** düğmesi görünür.

**Tüm alanlar** ile gizlenen alanları açıp elle düzenleyebilirsin. Görünüm seçimi değerleri veya Koru/Kullan kararlarını değiştirmez. Yazdığın alan aynı değere dönse bile yazarken kaybolmaz; odağı başka yere alınca görünüm güncellenir. Kitap başına görünüm tercihi çalışma kaydına dahildir. Baskı seçmeden yapılan elle düzenleme bütün alanlarla başlar.

## Kaydet / devam et sayfanın altında

**İstersen sonra devam et** bölümü çalışma alanından sonra, sayfanın altbilgisinden önce yer alır. Kaydet, Kaydı sil ve kayıt varsa Devam et / Yeni çalışma aç burada bulunur. Otomatik kayıt eklenmedi. Kayıt bulununca üstteki durum satırı aşağıdaki Devam et düğmesine yönlendirir.

0.11.0'dan kaydedilmiş eski bir çalışmayı ilk kez açarken, etiketler orijinal dosyalardan kendi Künye sunucunda yeniden okunur. Bu işlem dış kaynak araması veya gönderim yapmaz; başlık, kapak ve diğer seçimlerini değiştirmez. AUTH_TOKEN kullanılıyorsa önce Bağlantı ayarına gir. Yenilenmiş kaydı saklamak için tekrar Kaydet gerekir. Depolama şeması 2'dir; eski kayıt okunur, yeni kayıt önceki uygulama sürümünde açılamayabilir.

## Önizleme denemesi

1. Deneme kitabını Düzenle'de aç. Roman / Gizem etiketlerinden birini sil, yeni bir etiket ekle. Koru/Kullan seçimini değiştir.
2. Baskı ara ve seç. Aynı/boş satırlar gizlenmeli. Tüm alanlar ile geri açılmalı.
3. Alttan Çalışmayı kaydet; yenile ve Devam et. Etiketler ve görünüm tercihi geri gelmeli.
4. EPUB veya KEPUB indir; yeni dosyanın etiketlerini ve kapağını kontrol et.
5. Telefonda büyük yazı/koyu tema ile alttaki Kaydet bölümünün ve sabit indirme çubuğunun kullanılabildiğini dene.

Yerel önizleme kaynak ve posta deneme verilerini kullanır; gerçek e-posta gönderilmez. NAS/Azure kurulumu veya GitHub imaj yayını bu önizlemeyle yapılmaz.
