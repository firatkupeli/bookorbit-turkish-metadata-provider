> Bu belge yerel önizleme aşamasının tarihsel kaydıdır. Sonraki NAS kabulü
> [güncel doğrulama kaydında](preview-verification-0.6.0.json) bulunur.

# 0.6.0 — yerel önizleme

29 Kasım 2026. Bu çalışma 0.5.0 kaynaklarının ayrı bir kopyasıdır. Çalışan NAS,
Azure, kişisel `.env`, ağ, sabit IP ve BookOrbit bağlantısı değiştirilmedi.
Üretim uygulaması `main:app`, yerel deneme uygulaması `tests.preview_delivery_app:app`.
Test posta kutusu ve sahte SMTP yalnız deneme uygulamasındadır.

## Deneme

Yerel sunucu: `http://127.0.0.1:18086/`. Kobo alıcı sayfası: aynı adresin `/k` yolu.

1. Hazır deneme kitabıyla veya kendi EPUB'unla karşılaştırma ekranını aç.
2. Görünüm bölümünden **Açık · Mavi / Koyu · Gece**, yazı boyutundan **Büyük** seç.
3. Kindle / e-posta bölümünde **Kod al** düğmesine bas. Yerel denemede kod, aynı
   paneldeki **Test posta kutusu** içinde görünür; gerçek e-posta gönderilmez.
4. Altı haneli kodu yaz ve gönder. Sonuç, bunun bir önizleme olduğunu açıkça söyler.
   Kod alanı ve gönder düğmesi kapanır; ikinci dosya için yeni kod gerekir.
5. `/k` sayfasındaki kodu editördeki Kobo bölümüne yazıp gönder. Alıcı sayfasında
   kitabın indirme bağlantısı görünür. Bu test gerçek Kobo donanım kabulü değildir.

Görünüm tercihi tarayıcıda saklanır. Kitap, e-posta kodu veya posta parolası bu
tercih kaydına yazılmaz. QR ve bağlantılar ziyaret edilen adresi kullanır; alan adı
sabitlenmez. Eski `/receive` yolu aynı sayfayı sunar.

## Dosya başına kod

- Kullanıcı okuyabildiği normal e-posta adresini ve Kindle alıcı adresini girer.
  Normal e-posta eki isteniyorsa iki adres aynı olmalıdır.
- Kod **10 dakika** geçerlidir. En fazla **5** yanlış deneme yapılabilir.
- Kod; hazırlanmış EPUB'un SHA-256 özeti, doğrulama adresi ve hedef adresle bağlıdır.
  Dosya, seçilen alanlar, kapak veya alıcı değişirse yeni kod alınır.
- Kodun kendisi üretim API yanıtında, URL'de veya kalıcı depoda bulunmaz; sunucuda
  yalnız gizli anahtarla üretilmiş doğrulama özeti tutulur. Oturumlar bellektedir;
  yeniden başlatma bekleyen kodları geçersiz kılar.
- SMTP denemesinden **önce** kod tüketilir. Bağlantı kesilip sonucun belirsiz
  olduğu durumda otomatik tekrar yapılmaz; aynı kodla ikinci gönderim başlatılmaz.
- Aynı kod isteğinin ağ nedeniyle tekrarlanması ikinci kod e-postası üretmez.
  Yeni kod aynı dosyanın önceki kodunu geçersiz kılar.
- Posta sunucusunun kabulü, kitabın Kindle cihazına ulaştığının kanıtı değildir.
  Normal e-postayı doğrulamak ayrı Kindle adresinin sahipliğini kanıtlamaz;
  Kindle hesabında sunucunun gönderen adresinin onaylanması gerekir.

## Sonraki NAS denemesi için ayarlar

Bu aşamada NAS'a yükleme yapılmadı. Mevcut Gmail SMTP değişkenleri kullanılır.
Yeni akış açıkça etkinleştirilir; örneklerde varsayılan kapalıdır:

```dotenv
MAIL_ENABLED=true
MAIL_CODE_ENABLED=true
MAIL_DAILY_LIMIT=20
```

`MAIL_DAILY_LIMIT`, kod e-postaları ve kitap e-postaları dahil ortak 24 saatlik
SMTP bütçesidir; 20 mesaj normalde 10 kod + 10 kitap demektir. Sayaçlar bellektedir,
yeniden başlatmada sıfırlanır. Kod taleplerinde adres başına 60 saniye bekleme,
istemci başına 10 dakikada 6 istek ve hedef başına saatte 6 istek sınırı vardır.
Doğrulama girişimleri istemci başına 10 dakikada 20 ile sınırlıdır.
Ters proxy başlıkları IP sınırını aşmak için güvenilir sayılmaz; aynı proxy'deki
kullanıcılar istemci kotasını paylaşabilir.

Eski `MAIL_ACCESS_TOKEN` ile sunucu sahibinin gönderim yolu ayrı, kapalı bir
panelde korunur. Kod kullanan ziyaretçiye bu anahtar verilmez. Mevcut
`AUTH_TOKEN` ve `MAIL_ALLOWED_RECIPIENTS` kısıtları yeni yolda da geçerlidir.
Kod, sağlayıcı API kimlik doğrulamasının yerine geçmez.

## Doğrulama kapsamı

Yerel sonuç: **330 pytest testi geçti**. Ruff kod/biçim, JavaScript sözdizimi,
gerçek editör Koru/Kullan tarih serileştirmesi, bağımlılık kilidi ve temiz yayın
girdisi kontrolleri geçti. Test istemcisinde mevcut Starlette/httpx kullanımıyla
ilgili bir kullanımdan kaldırma uyarısı var; test başarısızlığı yok.
İki Compose örneğinin çözümlenmiş yapılandırması 0.5.0 ile karşılaştırıldı:
yalnız sürüm ve iki yeni posta değişkeni farklı; ağ/IP şablonu, port, kimlik
doğrulama, hizmet adı ve konteyner güvenlik ayarları aynı.

Otomatik kontroller dosya/adres bağını, sürenin dolmasını, yanlış kod sınırını,
eşzamanlı isteklerde tek gönderimi, tekrarları, ortak kotayı, TLS ile SMTP kod
mesajını, `/k` uyumluluğunu ve değişen varlık adreslerini sınar.
Tarayıcıda açık/koyu tema, büyük yazı, kod alma/gönderme ve Kobo alıcı bağlantısı
yerel sahte posta ile denendi. Yeni sürümde gerçek Gmail, NAS ve fiziksel
okuyucu testi henüz yapılmadı.
Kitap adı değiştirildiğinde kod girişinin ve gönderimin kapanması ile görünüm
tercihinin sayfa yenilendikten sonra korunması da tarayıcıda doğrulandı.
Yerel Docker Engine bulunmadığından yeni imaj çalıştırılmadı; Ubuntu CI ve
sonraki NAS kabulü ayrıca gereklidir.

EPUB 2 → KEPUB yolundaki önceki sıkı EPUBCheck uyumsuzluk kaydı bu değişiklikle
çözülmüş sayılmaz; `DELIVERY-0.5.0.md` içindeki sınırlar geçerlidir.
