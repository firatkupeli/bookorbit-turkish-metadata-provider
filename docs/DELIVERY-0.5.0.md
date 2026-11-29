# Künye 0.5.0 — gönderim ve tarih önizlemesi

Bu sürüm yerel önizlemedir. NAS / Azure kurulumu ve GitHub yayını yapılmadı.

## Önizlemeyi dene

- Düzenleyici: http://127.0.0.1:18085/
- Kobo alıcı ekranı: http://127.0.0.1:18085/receive
- İlk açılışta tamamen örnek, EPUB 3 biçiminde bir kitap yüklenir. Kendi EPUB / KEPUB dosyanı da seçebilirsin.
- Önizlemede arama yanıtları test verileridir. Kaynaklara canlı istek yapılmaz.
- Alıcı ekranını ikinci sekmede aç, 6 karakterli kodu düzenleyiciye yaz. QR da aynı
  düzenleyiciyi kod dolu açar. Kobo’ya gönder; alıcıdaki bağlantıdan kitabı indir.
- Yerel adres yalnız bu bilgisayardadır. Telefonda QR / gerçek Kobo testi NAS
  kurulumunun erişilebilir adresiyle yapılacak; localhost cihazlar arasında paylaşılmaz.
- E-posta alanları deneme değerleriyle doludur. Deneme gönderimi gerçek SMTP
  bağlantısı kurmaz ve hiçbir adrese posta göndermez. Örnek anahtar gerçek kurulumda kullanılmaz.
- Yayın tarihini `27.02.2025` olarak değiştir; Kullan seçiliyken ISO tarihe dönüşür.
  `31.02.2025` için alan hatası görülür. Koru, özgün ISO saatini ve saat dilimini saklar.

## Gerçek kurulumda Gmail / Kindle

İki Compose ve iki `.env` örneğine aşağıdaki isteğe bağlı ayarlar eklendi:

```dotenv
READER_TRANSFER_ENABLED=true
MAIL_ENABLED=false
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_STARTTLS=true
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM=
MAIL_ACCESS_TOKEN=
MAIL_ALLOWED_RECIPIENTS=
```

SMTP_USERNAME gönderen Gmail adresi, SMTP_PASSWORD hesabın desteklediği Google
uygulama şifresidir. Gmail hesap şifresi / uygulama şifresi yalnız sunucudaki gerçek
`.env` içinde kalır; GitHub’a yüklenmez, web sayfasına yazılmaz. Uygulama şifresi
Google hesabında iki adımlı doğrulama gerektirir ve her hesap türünde sunulmaz.
SMTP_FROM boşsa kullanıcı adı kullanılır. STARTTLS ve sertifika doğrulaması zorunludur;
465 seçilirse baştan TLS kullanılır. Düz metin SMTP gönderimi açılmaz.

MAIL_ACCESS_TOKEN, webde gönderime izin veren ayrı, en az 24 karakterli rastgele
bir anahtardır; sağlayıcının AUTH_TOKEN değerini değiştirmez. Yalnız gönderime
izin verilecek kişilerle paylaşılır. Gmail şifresi yerine bu anahtar webde yazılır.
MAIL_ALLOWED_RECIPIENTS isteğe bağlı virgülle ayrılmış tam alıcı adresleridir.
Sunucunun ayarları tamamlanınca MAIL_ENABLED=true yapılır; eksik ayar metadata
hizmetini durdurmaz, yalnız e-posta gönderimi kapalı kalır.

Alıcı adresi kullanıcı tarafından webde girilir. Kindle için gönderen adresi Amazon
hesabında onaylı olmalıdır. Normal e-posta adresine kitap ek olarak ulaşır.
Standart EPUB gönderilir; KEPUB girişi açık bir açıklamayla reddedilir. Uzantıyı
EPUB olarak değiştirmek Kindle dönüşümü değildir. KEPUB’u Kindle için dönüştürme
bu sürümün kapsamında değildir. Kobo tarafında EPUB ve KEPUB aktarımı vardır.
E-posta eki en fazla 17 MiB; gönderen başına dakikada 1, uygulama genelinde günde
20 gönderim sınırı vardır. SMTP kabulü cihaz teslimi olarak gösterilmez.
Belirsiz ağ sonucunda otomatik yeniden gönderim yapılmaz; aynı işlem kimliğiyle
ikinci tıklama başarılı postayı çoğaltmaz. Kota / tekrar kaydı yeniden başlatmada
sıfırlanır; tek Uvicorn worker kullanılır.

[Google SMTP](https://developers.google.com/workspace/gmail/imap/imap-smtp),
[Google uygulama şifreleri](https://support.google.com/accounts/answer/185833?hl=tr).

## Kobo oturumları

- /receive, sağlayıcı anahtarını okuyucuya yazmadan kod / QR üretir. Dosyayı gönderen
  düzenleyici mevcut sağlayıcı kimlik doğrulamasına uyar.
- Kod 6 karakter ve 10 dakika geçerlidir. Alıcı, ayrı güçlü oturum belirteciyle
  yalnız kendi dosyasını görür; indirme bağlantısı ayrı rastgele yetki taşır.
- Bir kod bir kitap alır. İkinci kitap için Yeni kod oluştur seçilir.
- Aynı anda en fazla 24 oturum ve toplam 32 MiB geçici kitap alanı vardır. Mevcut
  25 MiB tek EPUB sınırı sürer. Büyük kitap kotayı doldurursa açık hata gösterilir.
- Dosya kendi sunucunun özel geçici dizininde tutulur; harici aktarma hizmetine gitmez.
  Süre kontrolü her istekte yapılır, temizleme döngüsü en geç 15 saniyede dosyayı
  kaldırır. Oturumu kapat / Yeni kod dosyayı kaldırır. Devam eden indirmede dosya
  tanıtıcısı kapanana kadar temizlik ertelenebilir.
- Tarayıcı kapanınca hemen silindiği iddia edilmez. Sayfa kapanırsa en geç oturum
  süresi ve temizleme döngüsü sonunda silinir. Sunucu yeniden başlarsa oturum biter.
- Dosya indirmeleri parça parça akar; eşzamanlı kitap yüklemeleri düzenleyiciyle aynı
  kilidi kullanır. Salt okunur kök, 64 MiB tmpfs ve 256 MiB bellek ayarları korunur.
- Okuyucu sayfası ES5 / XMLHttpRequest kullanır; WASM / editör paketi yüklemez.
  Gerçek Kobo modeli, yazılımı ve HTTPS uyumluluğu kullanıcı cihazında ayrıca sınanır.
- Bu özellik tarayıcıdan indirmedir; Kobo Stack aboneliği ve bulut eşitlemesi içermez.

## Korunan bağlantı

BookOrbit sağlayıcı anahtarı, API yolları, 8080 portu ve kimlik doğrulama davranışı
korundu. Mevcut NAS projesi / ağı / IP / ters proxy üzerinde değişiklik yapılmadı.
Önizleme yalnız yerel ayrı portta çalışır. NAS paketi kullanıcı bu önizlemeyi
onayladıktan sonra mevcut özel Compose üzerinden hazırlanır.

## Doğrulama

304 Python testi, Ruff ve JavaScript sözdizimi kontrolleri geçti. Ayrı Node testi,
gerçek editörün kısa gösterimden sonra tam tarih/saat değerini Koru ve dokunulmamış
Kullan seçiminde aynen göndermesini ve elle girişin ayrılmasını sınar.
Tarayıcıdan EPUB hazırlandı, kodla aktarıldı, alıcı bağlantısından indirildi. İndirilen
EPUB içinde yayın tarihi `2025-02-27` olarak doğrulandı. Sahte SMTP gönderimi
başarılı; STARTTLS sırası, ek bütünlüğü ve hata eşlemesi otomatik sınandı.

Gerçek Gmail teslimi, fiziksel Kobo / Kindle, NAS, yerel Docker çalışma testi ve
bu sürümün GitHub CI testi henüz yapılmadı. Windows resmi Go kontrolcüsünü
çalıştırmayı engelliyor; korunan Ubuntu CI adımı yayında kullanılacak.

Tarayıcıdan indirilen EPUB 3 deneme kitabı ve ondan oluşturulan KEPUB,
EPUBCheck 5.4.0 ile 0 hata / 0 uyarı aldı. Bu sonuç yalnız o örneklere aittir.
Önceki EPUB 2 sentetik örneğinde, dönüştürücünün HTML5 nitelikleri ile OPF sürümü
arasında sıkı EPUBCheck uyumsuzluğu görüldü. Otomatik olarak tüm EPUB 2 / KEPUB
çıktılarının genel EPUB standardına uyduğu iddia edilmez; EPUB 3 anahtarı ayrı
seçim olarak kalır. Bu eski dönüşüm yolu ayrıca incelenecek.
