# Künye 0.11.0 önizleme rehberi

Bu sürüm önce yerel önizlemede denenir. NAS ve Azure kurulumu, Gmail ayarları ve BookOrbit bağlantısı bu önizleme tarafından değiştirilmez.

## Çalışmayı kaydet ve devam et

1. EPUB/KEPUB kitaplarını yükle ve seçimlerini yap.
2. **Çalışmayı kaydet** düğmesine bas; kaydedildi mesajını bekle.
3. Aynı tarayıcıda ve aynı site adresinde geri geldiğinde **Devam et** seç.

Kayıt; özgün dosyaları, kitap sırasını, seçili kitabı ve sekmeyi, alan düzenlemelerini, Koru/Kullan seçimlerini, yüklediğin ve alınmış kaynak kapaklarını, çıktı tercihlerini, liste aramasını ve filtresini kapsar. Kaynak kapakları geri yüklenirken yeniden indirilmez. Hazırlanmış çıktılar yeniden oluşturulur. Kayıt geri yüklemek arama veya gönderim başlatmaz.

**Otomatik kayıt yoktur.** Sonraki değişiklikler için yeniden Kaydet'e bas. Kitapların sunucuda çalışma arşivi olarak tutulmaz; bu tarayıcının IndexedDB alanında saklanır. Başka bir tarayıcı veya başka site adresi bu kaydı görmez. Tarayıcı verilerini silmek veya tarayıcının depolama alanını temizlemesi kaydı kaldırabilir. Depolama hatasında başarı mesajı verilmez ve önceki tamamlanmış kayıt korunur.

Erişim anahtarları, yönetici gönderim anahtarı, e-posta adresleri ve doğrulama kodları kaydedilmez. SMTP ayarları sunucuda kalır. Geri yüklemeden sonra gereken anahtarı/alıcıyı yeniden gir ve her kitap için yeni kod al.

**Yeni çalışma aç**, önceki kaydı saklayarak yeni kitaplarla başlamanı sağlar. **Kaydı sil**, yalnız bu tarayıcıdaki çalışma kaydını siler; listede açık kitapları kapatmaz. Bir sonraki Kaydet önceki kaydın yerini alır. Her site adresinde tek çalışma kaydı vardır.

## Kitaplarını ara ve süz

**Kitaplarında ara** alanı etkin başlık, yazar ve dosya adını arar. Türkçe büyük/küçük harfler desteklenir. **Tümü / Hazır / Kontrol bekleyen / Hatalı** filtresi aramayla birlikte çalışır. Görünen/toplam sayısını takip et; **Filtreleri temizle** tüm listeyi getirir. Filtreler dosyaları veya düzenlemeleri silmez.

**Görünenleri seç** yalnız görünür geçerli kitaplara uygulanır. Toplu arama ve ZIP indirme, görünür ve seçilmiş kitapları kapsar. Kapsam, düğmelerin yanında yazılır. Bir kitap hazırlanıp Hazır olunca Kontrol bekleyen filtresinden çıkar; görmek için Hazır veya Tümü seç.

## Yalnız boş alanları doldur

Kitaplar sekmesindeki toplu seçeneklerde bu kutuyu işaretle, uygulanacak alanları seç ve **Seçilenlerin bilgilerini bul** düğmesine bas. Tek bir tam ISBN eşleşmesi bulunursa, seçtiğin alanlardan yalnız etkin değeri boş olanlar doldurulur. Dolu bilgiler, elle düzenlediğin veya bilerek temizlediğin alanlar korunur. Farklı bir seri adı için kaynak sıra numarası alınmaz.

Mevcut kapak varsayılan olarak korunur. Boş alan seçeneği tek başına kaynak kapağını etkinleştirmez. Kitaba daha önce seçtiğin kapak da metaveri aramasında korunur. Belirsiz eşleşmeler Kontrol bekleyen durumunda kalır; kaynak veya dosya hataları Hatalı filtresinde görünür. Alanları ve baskıyı Düzenle sekmesinde gözden geçirebilirsin.

## Kindle'a ilk gönderim

Gönder → Kindle bölümündeki rehber bu sunucunun **gerçek gönderici adresini** gösterir. **Adresi kopyala** ile kopyala; Amazon İçerik ve Cihaz Yönetimi → Preferences → Personal Document Settings → Approved Personal Document E-mail List altında onaylı adreslere ekle. Bu, Künye'nin gönderici adresidir; kendi Kindle adresin değildir.

Doğrulama kodunu okuyabildiğin normal e-posta adresine al. Kitap, Amazon hesabında görünen kendi @kindle.com adresine gider. Kod al düğmesi Amazon'daki gönderici onayını yapmaz. Önceden reddedilen kitabı göndericiyi onayladıktan sonra yeni kodla tekrar gönder.

Gösterilen adres SMTP_FROM, boşsa SMTP_USERNAME değerinden gelir. Sunucuya yeni SMTP ayarı eklemek gerekmez. Bu yerel önizlemede posta ve kaynak yanıtları deneme verisidir; gerçek e-posta gönderilmez.

## Önizlemede denenecekler

- 4 deneme kitabında İPEK ile ara; dosya adı ve durum filtresini birleştir. Görünenleri seç ile kapsamı kontrol et.
- Boş alanları doldur; başlık, yazar ve kapağın korunduğunu, boş yayınevi/açıklamanın dolduğunu gör.
- Başlık veya seri alanını elle düzenle, kapak ve KEPUB tercihini değiştir. Kaydet, yenile ve Devam et.
- Kitapların, filtrelerin ve seçimlerin geri geldiğini; anahtar/alıcı/kodların boş olduğunu gör.
- Çıktıyı indir; Kindle rehberindeki gönderici adresini kopyala.
- Kaydı sil; açık kitapların kaldığını, yenilemede kayıt teklifinin kaybolduğunu gör.
