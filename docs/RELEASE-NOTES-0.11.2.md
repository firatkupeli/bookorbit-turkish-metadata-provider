# Künye 0.11.2 — çalışmanı sakla, kitabını düzenle ve onar

0.10.0'dan bu yana eklenenler:

- **Kaydet / devam et:** kitaplarını, düzenlemelerini, kapak ve çıktı tercihlerini isteğe bağlı olarak bu tarayıcıda sakla. Otomatik kayıt yapılmaz; e-posta adresleri, anahtarlar ve gönderim kodları kaydedilmez.
- **Daha pratik toplu işlem:** kitap adı, yazar veya dosya adında arama; Tümü / Hazır / Kontrol bekleyen / Hatalı filtreleri. Yalnız boş alanları doldurma seçeneği dolu ve elle düzenlenmiş alanları korur. Kapaklar varsayılan olarak korunur.
- **Etiketler:** mevcut EPUB/KEPUB etiketlerini gör, elle ekle veya çıkar ve Koru / Kullan ile seç. Etiketler mevcut kitaptan veya elle düzenlemeden gelir; kaynaklardan otomatik yeni etiket getirilmez.
- **Daha kısa karşılaştırma:** baskı seçince yalnız farklı alanlar görünür. Aynı ve iki tarafı da boş alanları Tüm alanlar ile açabilirsin. Kaydet / devam et bölümü sayfanın altındadır.
- **Kindle ilk kullanım rehberi:** sunucuda ayarlı gönderen adresini kopyala ve Amazon'un onaylı gönderenler listesine ekle.
- **Onarmayı dene / Onarımı geri al:** desteklenen basit XHTML karakter, ampersand ve boş eleman hatalarını yalnız isteğinle düzelt; ardından kitabı yeniden kontrol et. Özgün dosya, metaveri ve kapak seçimleri korunur.
- **Bu kitabı atla:** sorunlu kitabı ve düzenlemelerini listede tutarak diğerine geç. Atlanan kitap Hazır sayılmaz; diğer hazır kitaplar ZIP indirilebilir. XML hatalarında varsa satır ve sütun gösterilir.

**Doğrulama:** 390 yerel otomatik test ve örnek kitaplarla tarayıcı kontrolleri geçti. NAS testleri ve onarımın çalışması kullanıcı tarafından doğrulandı. Yayın paketindeki uygulama kodu kabul edilen NAS sürümüyle aynıdır. GitHub Actions ve imaj yayını ayrıca kontrol edilmelidir.

**Güncelleme:** yeni ortam değişkeni gerekmez. Mevcut Compose, ağ, IP, Gmail ayarları ve BookOrbit sağlayıcı adresini koru. Genel pakette gerçek .env, kişisel SMTP hesabı ve özel NAS yapılandırması yoktur.

**Sınırlar:** onarım eksik bölüm/görsel üretmez veya belirsiz içerik tahmini yapmaz. Kalan hatalar raporda tutulur. Tarayıcı kayıt şeması 3 eski 1/2 kayıtları okuyabilir; yeni kayıt eski sürümde açılamayabilir. Tarayıcı verileri temizlenirse kayıt silinebilir. SMTP kabulü Kindle'a teslim onayı değildir. Kaynak sitelerin erişim engelleri devam edebilir.
