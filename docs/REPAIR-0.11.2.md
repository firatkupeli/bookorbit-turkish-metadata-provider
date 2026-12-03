# Künye 0.11.2 — onarım ve kitabı atlayarak devam etme

Dosya kontrolünde hata bulununca **Uygula ve sıradaki**, kitabı Hazır saymadan bulunduğun kitapta kalır. 0.11.2 bu durumda iki açık yol ekler.

## Onarmayı dene

Kitap kontrolünde XML hatası varsa **Onarmayı dene** düğmesi açılır. Yalnız sen bastığında, kitabın çalışma kopyasında basit XHTML düzeltmeleri denenir:

- XML'de tanımlanmamış, bilinen HTML karakter adları (`&nbsp;`, `&mdash;` gibi) sayısal karakter başvurularına çevrilir.
- Kaçışsız, açıkça metin olan `&` işaretleri XML'e uygun yazılır.
- Uygun XHTML bağlamındaki kapanmamış boş elemanlar (`<br>`, `<img>` gibi) kapatılır.

Yalnız yeniden güvenli ve sıkı XML ayrıştırmasından geçen değişiklikler uygulanır. Yorumlar ve CDATA içeriği değiştirilmez. Bölüm, görsel, font, kimlik ve okuma sırası silinmez veya tahmin edilerek yeniden kurulmaz. Karakter kodlaması tahmin edilmez; geçersiz UTF-8, bilinmeyen entity, iç DTD/entity bildirimi ve belirsiz kapanış hataları bu onarımın dışındadır. Eksik bölüm/görseller otomatik üretilmez.

Onarımın ardından dosya yeniden kontrol edilir; kaç dosyada kaç düzeltme yapıldığı ve kalan hata sayısı gösterilir. Bir bölüm düzelip diğeri düzelmediyse, düzelmeyen bölüm özgün baytlarıyla kalır ve hata raporunda görünür. Hata sıfırlanırsa Uygula ve sıradaki ile hazırlamayı tamamlayabilirsin. Bu kontrol, EPUBCheck veya cihazda görsel test yerine geçmez.

Özgün yüklediğin dosya tutulur. Metaveri ve kapak seçimlerin, onarılmış çalışma kopyasına çıktı hazırlanırken uygulanır. **Onarımı geri al** yalnız bu içerik düzeltmelerini kaldırır; metaveri düzenlemelerini silmez. Çalışmayı açıkça kaydedersen özgün dosya ve onarılmış çalışma kopyası birlikte bu tarayıcıda saklanır. Kayıt şeması 3'tür; eski 1/2 kayıtlar okunur, yeni kayıt eski uygulamada açılamayabilir. Alıcı adresleri, anahtarlar ve kodlar yine kaydedilmez.

## Bu kitabı atla

Toplu çalışmada bir kitap onarılamıyorsa **Bu kitabı atla** ile diğerine geç. Kitap, düzenlemelerin ve hata kaydıyla listede kalır; Hazır olarak işaretlenmez. Hazır kitapların ZIP indirmesi devam eder. Atlanan kitap otomatik sırada tekrar tekrar önüne gelmez; listeden açıp düzenlediğinde yeniden hazırlayabilirsin.

## Daha açık rapor

XML ayrıştırması konum veriyorsa hata mesajı satır/sütun gösterir. Kapak keşfi bozuk bir bölüme rastladığında metaveri okuması tümden kesilmez; hata ayrıca denetlenip raporlanabilir.

## Önizleme testi

Yerel önizlemedeki **2 hatalı bölüm örneği** düğmesi iki özgün deneme kitabı ekler. İlkinde basit hatalar iki bölümde düzeltilebilir; ikincisinde bir bölümdeki belirsiz hata kalır.

1. İlk kitapta Uygula ve sıradaki seç: iki XML hatası gösterilir.
2. Onarmayı dene: iki dosyada beş düzeltme ve sıfır kalan hata beklenir.
3. İstersen kaydet/yenile/devam et; onarılmış kopya ve metaveri düzenlemesi geri gelmeli.
4. EPUB/KEPUB indir veya Uygula ve sıradaki ile devam et.
5. İkinci kitapta hazırlama + onarım dene: bir hata kalmalı. Bu kitabı atla ile listeye dön; ilk Hazır kitabın ZIP düğmesi etkin olmalı.

Bu örnekler kullanıcının gerçek kitabının bir kopyası değildir. NAS testleri ve onarımın çalışması kullanıcı tarafından başarılı bildirildi. Gerçek EPUB bağımsız inceleme için sağlanmadığından bildirilen bölümlerin özel nedeni doğrulanmadı. Yayın paketindeki uygulama kodu kabul edilen NAS paketiyle aynıdır; bu örnek önizleme gerçek e-posta göndermez veya canlı kaynaklara bağlanmaz. Güncelleme için yeni ortam değişkeni gerekmez; mevcut ağ/IP/Gmail/BookOrbit ayarlarını koru.
