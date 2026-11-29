# Künye — EPUB & KEPUB Atölyesi

[English](README.en.md)

> **0.6.0 / erken beta yayın adayı.** Kobo için kod/QR ile aktarım ve kısa `/k`
> adresi, Gmail SMTP ile dosya başına tek kullanımlık e-posta kodu, açık/koyu mavi
> tema ve büyük yazı seçeneği. Tarih alanında örnekler, takvim ve özgün saat ayrıntısı.
> [Gönderim kurulumu](docs/SENDING-0.6.0.md) · [Yenilikler](docs/RELEASE-NOTES-0.6.0.md)

BookOrbit için Python 3.12 ve FastAPI ile geliştirilmiş, MIT lisanslı bağımsız
Türkçe metadata sağlayıcısı ve web editörü. BookOrbit veya kaynakların resmi ürünü değildir.

Yeni aramalar **Kitapyurdu** ve deneysel **Kitapseç** kaynaklarını aynı toplam
süre bütçesiyle sorgular. Sonuçlar dönüşümlü sıralanır; bir kaynak hata verirse
bulunan diğer kayıtlar `partial: true` ile döner. Webde tek kaynak seçimi de vardır.
1000Kitap yeni arama ve kaynak seçiminden çıkarıldı; eski `/book/1000kitap:<id>`
kayıtları için yalnız kayıt erişimi sürer. `turkish-metadata` sağlayıcı anahtarı,
API yolları, `kitapyurdu:<id>` ve `kitapsec:<ISBN-13>` kimlikleri korunur.

**Doğrulama:** 330 yerel otomatik test, Ruff, JavaScript sözdizimi, editör tarih
serileştirmesi ve bağımlılık kilidi kontrolü geçti. Kullanıcı 0.6.0 NAS kurulumunu
ve kendi testlerini başarılı bildirdi. Yayın kaynaklarının çalışma dosyaları NAS
paketiyle aynıdır. Bu sınırlı kullanıcı kabulüdür; gerçek Kindle cihaz teslimi
ve fiziksel ARM64 testi doğrulanmadı. **0.6.0 GitHub CI ve imaj yayını bu paket
hazırlanırken bekleniyor.** Resmî API kontrolcüsü ve Docker kontrolleri Ubuntu CI'da çalışır.
[Doğrulama kaydı](docs/preview-verification-0.6.0.json) · [Sürüm notları](CHANGELOG.md)

## Kaynak erişimi

Belgelenmiş, herkese açık bir Kitapyurdu metadata API'si doğrulanamadı.
Sağlayıcı, gerçek HTTP yanıtlarıyla doğrulanan arama ve ürün **HTML sayfalarını**
JSON-LD ve HTML alanlarından okur. Tahmini API adresi, giriş bilgisi veya
CAPTCHA aşımı kullanmaz; çalışma sırasında robots.txt kurallarını denetler.

**Metadata otomasyonu ve açıklama/kapakların yeniden kullanımı için açık izin
doğrulanmış değildir.** robots.txt bir içerik lisansı değildir; MIT yalnız bu
projenin kodunu kapsar. Erişim yönteminin ve incelenen koşulların ayrıntıları:
[kaynak erişimi](docs/SOURCE_ACCESS.md), [üçüncü taraf bildirimleri](THIRD_PARTY_NOTICES.md).
Kendi kullanımınızın koşullara uygunluğunu kaynakla netleştirin.

## Desteklenen bilgiler

| Bilgi | API alanı | Not |
| --- | --- | --- |
| Başlık / yazar | `title`, `authors` | UTF-8 ve Türkçe karakter desteği |
| Açıklama | `description` | HTML temizlenir, düz metin döner |
| Kapak | `cover` | BookOrbit API'sinde gerçek URL; web editörü seçilen kapağı indirebilir |
| Yayınevi | `publisher` | Baskıya ait değer |
| Yayın tarihi / yılı | `publishedDate`, `publishedYear` | ISO tarih / dört haneli yıl |
| Sayfa sayısı | `pages` | BookOrbit destek bildirimi: `pageCount` |
| Dil | `languageCode` | Kaynakta doğrulanan dil |
| ISBN | `isbn13`, `isbn10` | Kontrol basamağı doğrulanır |
| Çevirmen | `translators` | Uzantı; BookOrbit henüz içe aktarmaz |

Yalnız kitap türü desteklenir. Subtitle, ilk yayın tarihi, seri, tür, puan ve sesli
kitap alanları bildirilmez. Eksik bilgiler uydurulmaz; çevirmenler yazarlara eklenmez.
Kitapyurdu yayın tarihi, eserin ilk yayın tarihi olarak yorumlanmamalıdır.

Arama başlık, yazar ve ISBN alır. ISBN verildiğinde yalnız tam ISBN eşleşmesi
döndürülür. ISBN'siz aramada bilinen farklı yazarlar elenir; başlık/yazar benzerliği
adayların sırasını belirler. Kaynağın indeksi bazı geçerli ISBN'lerde boş döner:
soğuk önbellekte **ISBN ile birlikte başlık ve yazarı da gönderin**. İndeksin
tamamı taranmaz; her sorgu için sonuç garantisi yoktur.
Geçersiz ISBN yanında başlık veya yazar varsa metin araması yapılır; yalnızca
geçersiz ISBN gönderilirse 400 döner. ISBN'siz aramada farklı dildeki yazar
aliasları eşleşmeyebilir; bu durumda doğrulanmış ISBN kullanın.

## Docker ile kurulum

Docker Engine ve Compose v2 gerekir. Genel pakette kişisel IP, ağ adı veya
hazır erişim anahtarı bulunmaz; mevcut ağınızı `.env` içinde belirtin.

### Kaynak koddan kurulum — 0.6.0

1. Kaynak dosyalarını tek klasöre çıkarın; `Dockerfile`, `app` ve `main.py`
   aynı kökte olmalıdır.
2. `.env.example` dosyasını `.env` adıyla kopyalayın.
3. `BOOKORBIT_NETWORK` alanına BookOrbit sunucu konteynerinin bağlı olduğu
   mevcut Docker ağını yazın. Bu alan örnek dosyada boş bırakılmıştır.
4. `PROVIDER_IMAGE` boşken proje klasöründe çalıştırın:

   ```sh
   docker compose config --quiet
   docker compose up -d --build
   docker compose ps
   ```

Compose mevcut ağı kullanır; yeni ağ veya veritabanı oluşturmaz. Port 8080
Docker ağına açılır. BookOrbit ve sağlayıcı aynı ağdan erişebilmelidir.
Web düzenleyicisi aynı servisin `/` adresindedir.

### Hazır 0.6.0 imajını kullanma

Bu yöntemi **v0.6.0 Publish container** işi başarıyla tamamlandıktan ve paket
Public olduktan sonra kullanın. İmaj adresi:

```dotenv
PROVIDER_IMAGE=ghcr.io/firatkupeli/bookorbit-turkish-metadata-provider:0.6.0
```

Kendi `.env` dosyanızda bu değeri ayarladıktan sonra:

```sh
docker compose config --quiet
docker compose pull
docker compose up -d --no-build
docker compose ps
```

Yayımlanmış Public imajı indirmek için GHCR oturumu veya kişisel token gerekmez.
`--no-build` hazır imaj yerine yerel kaynak derlenmesini önler.

### Synology DS224+

Ortak ağ veya macvlan kurulumu için [Synology rehberini](docs/SYNOLOGY.md) kullanın.
Ağ ve kullanılacak boş IP'yi kendi kurulumunuza göre girin. NAS kurulum
klasöründe yalnız seçtiğiniz Compose dosyasını `docker-compose.yml` adıyla
kullanın; alternatif örneği `.bak` olarak saklayabilirsiniz.
DS224+ örneği `linux/amd64` içindir. Yayın iş akışı amd64/arm64 imajlarını
hazırlar; fiziksel ARM64 çalışma testi yapılmamıştır.

## BookOrbit'e ekleme

Settings → Library → Metadata → Providers → External bölümünde sağlayıcı ekleyin:

| Ayar | Değer |
| --- | --- |
| Address | `http://turkish-metadata:8080` — ortak Docker ağı için |
| Authorization header | `AUTH_TOKEN` boşsa boş; ayarlıysa `Bearer <kendi-tokenınız>` |
| Allow private address | Açık |
| Timeout | 15 saniye veya üzeri |

Sabit macvlan IP kullanıyorsanız adresi kendi seçtiğiniz IP ve 8080 portuyla girin.
HTTPS/domain veya Web Station yerel Docker bağlantısı için gerekmez.
Önce **Test**, ardından ISBN'si bilinen tek kitapta elle arama yapın.

### Otomatik metadata / Field Rules

Sağlayıcıyı kullanılacak alanlara `+ Add` ile ekleyip ilk sıraya sürükleyin.
Yalnız sağlayıcıyı kaydetmek otomatik doldurmaya katılması için yeterli değildir.

| Field Rules alanı | Başlangıç önerisi |
| --- | --- |
| Description | Türkçe sağlayıcı ilk; **If provided** |
| Title, Authors, Book cover | Türkçe sağlayıcı ilk; **Fill gaps** |
| Publisher, ISBNs, Published year | Türkçe sağlayıcı ilk; **Fill gaps** |
| Language, Page count | Türkçe sağlayıcı ilk; **Fill gaps** |

**Fill gaps** mevcut dolu değeri korur. **If provided** kaynak değer döndürürse
mevcut değerin üzerine yazabilir. Description için öneri Türkçe açıklamayı
önceliklendirmek içindir; mevcut açıklamayı korumak istiyorsanız Fill gaps seçin.

Desteklenmeyen alanlara bu sağlayıcıyı eklemeyin. Kaydedin, tek kitapta
**Auto-fill** çalıştırın, baskı/ISBN/yayınevi/kapak sonuçlarını inceleyip **Save**
ile onaylayın. İlk denemeyi toplu kütüphane üzerinde yapmayın.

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

## Ayarlar ve işletim

| Değişken | Varsayılan / açıklama |
| --- | --- |
| `BOOKORBIT_NETWORK` | Kurulumunuza göre zorunlu mevcut ağ |
| `PROVIDER_IPV4_ADDRESS` | Yalnız macvlan örneğinde zorunlu boş sabit IP |
| `PROVIDER_IMAGE` | Boş: yerel `bookorbit-turkish-metadata-provider:0.6.0` etiketi |
| `AUTH_TOKEN` | Boş: kimlik doğrulama yok; ayarlıysa Bearer gerekir |
| `USER_AGENT` | `BookOrbitTurkishMetadata/0.6.0`; mümkünse işletici iletişimi ekleyin |
| `SOURCE_INTERVAL_SECONDS` | 2; kaynak istekleri arasındaki en az süre |
| `REQUEST_TIMEOUT_SECONDS` | 5; tek kaynak isteği süresi |
| `DEADLINE_SECONDS` | 12; toplam arama bütçesi |
| `SEARCH_CACHE_TTL` / `BOOK_CACHE_TTL` | 900 / 86400 saniye |
| `CACHE_MAX_BYTES` | 16777216; serileştirilmiş önbellek veri sınırı |
| `API_REQUESTS_PER_MINUTE` | 60; süreç genelinde giriş isteği sınırı |
| `MAX_RESULTS` | 5; arama üst sınırı |
| `READER_TRANSFER_ENABLED` | true; kod/QR ile Kobo aktarımı |
| `MAIL_ENABLED` / `MAIL_CODE_ENABLED` | false / false; SMTP ve kod akışını ayrı açar |
| `MAIL_DAILY_LIMIT` | 20; kodlar ve kitaplar için ortak 24 saatlik SMTP bütçesi |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_STARTTLS` | smtp.gmail.com / 587 / true |
| `SMTP_USERNAME` / `SMTP_PASSWORD` / `SMTP_FROM` | Sunucunun SMTP hesabı; örneklerde boş |
| `MAIL_ACCESS_TOKEN` | İsteğe bağlı ayrı sunucu sahibi anahtarı; kod akışı için gerekmez |
| `MAIL_ALLOWED_RECIPIENTS` | İsteğe bağlı virgülle ayrılmış tam hedef adresler |

Önbellek bellektedir; yeniden başlatınca sıfırlanır. Bir worker kullanılır;
kaynak isteklerinin sırası ve istek sınırları süreç içinde tutulur. Birden çok
kopya bağımsız sınırlar oluşturur. Konteyner salt okunur dosya sistemi, ayrı
kullanıcı ve 256 MiB bellek sınırıyla çalışır. CPU kotası gerektirmez.

`/healthz` süreç sağlığını bildirir; Kitapyurdu erişiminin başarılı olduğunu
göstermez. EPUB web editörü `/` adresindedir; sunucu ayarları `.env` ile yönetilir.
FastAPI'nin etkileşimli API belgesi `/docs` adresindedir.

## API ve geliştirme

- `GET /provider/info` — kalıcı anahtar `turkish-metadata`, sürüm, yetenekler.
- `GET /search?query=...&author=...&isbn=...&limit=5&mediaType=book`
- `GET /book/{providerId}` — örneğin URL-encoded `kitapyurdu:711075`.
- 400 geçersiz sorgu, 401 kimlik doğrulama, 404 bulunamadı, 429 istek sınırı,
  502/503 kaynak hatası. Süre bütçesi dolduğunda kısmi sonuç bildirilebilir.

Kurulum, internetsiz testler, yeni adaptör ekleme ve resmi uygunluk denetimi:
[CONTRIBUTING.md](CONTRIBUTING.md).
Güvenlik: [SECURITY.md](SECURITY.md).
Yayın hazırlama: [docs/PUBLISHING.md](docs/PUBLISHING.md).

## Lisans

[MIT](LICENSE). Üçüncü taraf metadata, açıklamalar ve kapakların hakları ilgili
sahiplerinde kalır. Kaynaklardan alınan içerik için MIT lisansı verilmez.
