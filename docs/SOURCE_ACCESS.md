# Kitapyurdu erişim incelemesi

## Künye web arayüzünde Open Library

Open Library, seçili kaynak veya Tüm kaynaklar üzerinden arandığında belgelenmiş
[`search.json` API'si](https://openlibrary.org/dev/docs/api/search) kullanılır.
Yalnız https://openlibrary.org üzerindeki bu sabit uç noktaya, ilgili ISBN
ya da başlık/yazar ve gerekli baskı alanları gönderilir. HTML sayfaları taranmaz.
İstek başına yanıt boyutu ve süre sınırlıdır. İstekler aralıklıdır, önbelleğe
alınır ve 429 yanıtındaki Retry-After uygulanır.

ISBN, yayınevi, dil ve yıl dönen baskıdan alınır. Bu önizleme Open Library'den
kapak veya açıklama almaz. Kaynak, Otomatik arama ve BookOrbit sağlayıcı aramasına
eklenmez. [Open Library API kullanım kuralları](https://openlibrary.org/developers/api).

0.8.0 aramaları Kitapyurdu ve Kitapseç ile çalışır.
Bu dosyanın aşağıdaki tarihli kayıtları Kitapyurdu incelemesine aittir.

İnceleme: 27 Kasım 2026. Bu kayıt o gün doğrulanan yöntemi açıklar; koşulların
değişmeyeceğine veya bir içerik kullanım izni bulunduğuna ilişkin beyan değildir.

## Doğrulanan yöntem

Belgelenmiş, herkese açık bir resmi metadata API'si bulunamadı. Uygulama,
[Kitapyurdu ana sayfasında](https://www.kitapyurdu.com/) gözlenen arama bağlantısı
ve gerçek HTTP yanıtlarıyla doğrulanan şu HTML yollarını kullanır:

- Arama: `https://www.kitapyurdu.com/index.php?route=product/list&filter_name=...`
- Sayısal detay: `https://www.kitapyurdu.com/index.php?route=product/product&product_id=...`
- Kanonik örnek:
  [Otomatik Portakal](https://www.kitapyurdu.com/kitap/otomatik-portakal-ciltsiz/51855.html).
- Kitap JSON-LD'si ve görünür ürün alanları; kapakta sayfanın gerçek
  `img.kitapyurdu.com` URL'si. BookOrbit API'si URL döndürür. 0.2.0 web editörü,
  kullanıcı bir baskı seçtiğinde kapak önizlemesini bu sabit HTTPS kaynağından
  alır; seçilen kapak indirilmiş EPUB'a eklenebilir. Görsel sunucusunun
  robots.txt kuralları, istek aralığı, boyut sınırı ve yönlendirme denetimi uygulanır.

Gizli/mobil API, hesap oturumu, tahmini JSON uç noktası, CAPTCHA çözümü veya
403 engeli aşımı kullanılmaz. Aynı HTTPS origin'ine en fazla üç yönlendirme
izlenir; kaynak yanıtları 2 MiB ile sınırlıdır.

## Robots ve istek davranışı

[Metin sunucusunun robots.txt dosyası](https://www.kitapyurdu.com/robots.txt)
inceleme sırasında kullanılan arama/ürün yollarını engellemiyordu.
`/admin/`, `/system/`, `/image/`, `/img/`, `/download/` engelliydi.
[Görsel sunucusu](https://img.kitapyurdu.com/robots.txt) genel robotlara izin,
msnbot'a engel bildiriyordu. Görsel indirmeyi sağlayıcı yapmaz.

Uygulama robots.txt dosyasını çalışma sırasında önbellekli olarak denetler;
kurallar okunamazsa veya yol engellenirse ürün isteği göndermez.
Kaynak istekleri arasında varsayılan en az iki saniye vardır. 429 ve
Retry-After işlenir; hata halinde sınırsız yeniden deneme yapılmaz.
Önbellek ve toplam süre bütçesi gereksiz kaynak trafiğini azaltır.

## Kullanım koşulları ve haklar

İncelenen resmi sayfalar:
[Yardım](https://www.kitapyurdu.com/index.php?route=information/information&information_id=53),
[Hakkımızda](https://www.kitapyurdu.com/index.php?route=information/information&information_id=22),
[kayıt](https://www.kitapyurdu.com/index.php?route=account/register),
[KVKK](https://www.kitapyurdu.com/index.php?route=information/information&information_id=3).

Bu inceleme, otomatik metadata erişimi veya açıklama ve kapakların yeniden
kullanımı/dağıtımı için açık izin doğrulamaya yetmedi. **Erişim yöntemi
doğrulandı; kullanım ve yeniden dağıtım izni doğrulanmadı.**
robots.txt kuralları bu izinlerin yerine geçmez.

MIT lisansı proje kodu içindir. Üçüncü taraf metinler ve görseller hak
sahiplerine aittir. Depoda kapak dosyası, tam kaynak sayfa arşivi veya toplu
metadata veri seti yayımlanmaz; testlerde biçim doğrulaması için küçültülmüş
HTML parçaları bulunur. Bkz. [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
Yeni bir kaynak eklenirken aynı erişim ve koşul incelemesi ayrı yapılmalıdır.

## 1000Kitap — 0.4.0 deneysel kaynak

2026-11-28 tarihinde herkese açık HTML arama formundaki `/ara?q=…&bolum=kitaplar`
ve `/kitap/<sayısal-kimlik>` yolları doğrulandı. Kitap bilgisi sayfanın
`application/ld+json` Book kaydından okunur. Bu resmi API entegrasyonu değildir.
Yalnız `1000kitap.com` kitap sayfaları ve gözlenen `1k-cdn.com` kapak sunucusu
kullanılır; kullanıcıların verdiği başka sunuculara istek gönderilmez.

[1000Kitap robots.txt](https://1000kitap.com/robots.txt) ve
[kapak sunucusu robots.txt](https://1k-cdn.com/robots.txt) aynı erişim
denetiminden geçer. Giriş, CAPTCHA aşımı veya özel API kullanılmaz. Otomatik
erişim ve içerik yeniden kullanımı için ayrıca açık izin doğrulanmadı;
robots.txt bir içerik lisansı değildir. Tam açıklamalar ve kapak dosyaları
test kayıtlarına veya yayın paketine kopyalanmaz.

Bir kitapta tam ISBN eşleşmesi, boş önbellekle sayısal kimlikten yeniden
erişim ve 275 × 385 piksel JPEG kapağın okunması doğrulandı. Bu sınırlı
deneme kaynak kapsamı veya her baskıyı bulma garantisi değildir. Uyumsuz HTML,
erişim engeli veya süre aşımı kullanıcıya hata/kısmi sonuç olarak bildirilir.

## Kitapseç — 0.4.1 test adayı

Gerçek HTML araması, Windows-1254 form/yanıt kodlaması ve ürün kapakları
doğrulandı. ISBN tabanlı kalıcı kimlikler ve CDN robots.txt 404 davranışı
[0.4.1 kaynak incelemesinde](KITAPSEC-0.4.1.md#erişim-yöntemi) açıklanır.
Bu resmi API entegrasyonu değildir; otomasyon ve içerik yeniden kullanımı
için açık izin doğrulanmış değildir. Testler özgün sentetik HTML kullanır.
