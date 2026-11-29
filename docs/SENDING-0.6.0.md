# Künye 0.6.0 — Kobo / e-posta gönderimi

Bu özellikler 0.5.0 ve 0.6.0 NAS adaylarında geliştirildi; ilk ortak GitHub yayını
0.6.0 olarak hazırlanıyor. Kullanıcı NAS testlerini başarılı bildirdi. Gerçek
Kindle cihaz teslimi henüz doğrulanmadı. 0.6.0 CI/imaj yayını ayrıca kontrol edilir.

## Kobo ve e-posta ile gönderim

Kobo'nun tarayıcısında bu kurulumun `/k` sayfasını açın; eski `/receive` de çalışır.
Kodu düzenleyiciye girin veya telefonla QR'ı tarayın. İsterseniz çıktı biçimini
Kobo KEPUB seçip gönderin; okuyucuda görünen bağlantıya dokunarak indirin.
Her oturum bir kitap alır ve 10 dakika sürer. Bu, Kobo bulut eşitlemesi değildir.

E-posta isteğe bağlıdır. Mevcut çalışan SMTP ayarlarını koruyarak kendi `.env`
dosyanızda `MAIL_ENABLED=true` ve `MAIL_CODE_ENABLED=true` yapın. SMTP kullanıcı
adı/parola yalnız sunucuda kalır. Ayrıntılar: [gönderim kurulumu](docs/SENDING-0.6.0.md).
Normal e-posta için iki alana aynı adresi yazın. Kindle için ilk alan kodu
okuyabildiğiniz normal adres, ikinci alan `@kindle.com` kitap teslim adresidir.
Sunucunun gönderen adresi Amazon hesabında onaylı olmalıdır.

Kod 10 dakika geçerlidir; bir hazırlanmış dosya ve bir SMTP denemesi içindir.
Dosya, seçilen bilgiler veya alıcı değişirse yeni kod gerekir. Kod alma 60 saniye
beklemelidir; 5 yanlış deneme kodu kapatır. `MAIL_DAILY_LIMIT=20`, kod e-postaları
ve kitap ekleri dahil ortak 24 saatlik bütçedir. Sayaçlar yeniden başlatmada sıfırlanır.
Kullanıcıya uzun sunucu sahibi anahtarını vermek gerekmez. Mevcut `AUTH_TOKEN` ve
alıcı izin listesi yeni yolda da geçerlidir. SMTP kabulü cihaz teslimi anlamına gelmez.
Kindle e-posta eki standart EPUB ve en fazla 17 MiB olmalıdır; KEPUB girdisi reddedilir.

Görünüm menüsünden açık/koyu temayı, Yazı boyutu menüsünden Büyük seçeneğini seçin.
Tarih alanı örnek ve takvim içerir; Koru özgün tarih/saat metnini aynen saklar.

## Mevcut SMTP kurulumunu güncelleme

Çalışan kendi `.env` dosyanızı koruyun. `MAIL_ENABLED=true` zaten varsa değiştirmeyin.
Yeni satırlar aşağıdadır; aynı anahtarı ikinci kez eklemeyin:

```dotenv
MAIL_CODE_ENABLED=true
MAIL_DAILY_LIMIT=20
```

Güncel Compose örneği de bu iki değişkeni servisin environment bölümüne iletmelidir.
Yeni environment ile aynı konteyneri yeniden oluşturun; yalnız restart yeterli değildir.
Mevcut ağ, IP, SMTP hesabı, AUTH_TOKEN ve MAIL_ACCESS_TOKEN değerlerini koruyun.
İzin listesi kullanılıyorsa hedef o listede bulunmalıdır. İlk testte iki alana kendi
normal e-postanızı girin; Kod al, gelen kodu gir, küçük standart EPUB'u gönder.
Sonra Kindle hedefi için yeni kod alın. Uzun anahtar yalnız ayrı sunucu sahibi panelindedir.

## İlk kez SMTP kurma

Örneklerde MAIL_ENABLED ve MAIL_CODE_ENABLED kapalıdır. Gmail SMTP için
SMTP_HOST=smtp.gmail.com, SMTP_PORT=587, SMTP_STARTTLS=true kullanılır.
SMTP_USERNAME gönderen hesabın tam adresi, SMTP_PASSWORD o hesabın desteklediği
uygulama şifresi olmalıdır; gerçek değerler yalnız sunucunun `.env` dosyasında tutulur.
SMTP_FROM boşsa kullanıcı adı kullanılır. Sertifika doğrulaması kapatılmaz.
Google hesap desteği için [uygulama şifreleri](https://support.google.com/accounts/answer/185833?hl=tr)
ve [SMTP belgesi](https://developers.google.com/workspace/gmail/imap/imap-smtp).
Mevcut çalışan hesaba yeni parola üretmek gerekmez.

## Sınırlar

Kodlar yalnız bellek içinde, gizli anahtarlı özet olarak tutulur. Yeniden başlatma
bekleyen kodları ve kotaları sıfırlar. SMTP denemesinden önce kod tüketilir;
belirsiz ağ sonucunda otomatik yeniden gönderilmez. Önce gelen kutusunu kontrol edin.
İstek kimliğinin ağ nedeniyle tekrarı ikinci kod postası üretmez.
Ters proxy başlıkları güvenilir sayılmaz; aynı proxy arkasındaki kullanıcılar
istemci kotasını paylaşabilir. En fazla 64 e-posta kod oturumu tutulur.
Kobo dosyaları bu sunucuda süreli saklanır: toplam 32 MiB kuyruk, 24 oturum,
10 dakika süre; temizleme döngüsü 15 saniyedir. Tarayıcı kapanınca hemen silindiği
iddia edilmez. Dosyalar üçüncü taraf bir aktarım hizmetine gönderilmez.

Kobo EPUB / KEPUB kullanabilir. Kindle e-postasında KEPUB'u yeniden adlandırmak
standart EPUB dönüşümü değildir. Önceki EPUB 2 → KEPUB sıkı EPUBCheck bulguları
bu sürümle çözülmüş sayılmaz. [Önceki kapsam](DELIVERY-0.5.0.md).
