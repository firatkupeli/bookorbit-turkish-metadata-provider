# Künye 0.4.1 — Kitapseç test adayı

Bu sürüm henüz GitHub/GHCR'da yayımlanmadı. İlk kurulum mevcut 0.4.0 NAS
projesinde kaynak koddan yapılacak. Kullanıcıya özel NAS paketinin
`NAS-KURULUMU.txt` rehberi güncelleme ve geri dönüş adımlarını içerir.

## Kullanım

Web arama kaynağı olarak **Kitapseç · Deneysel** veya **Tüm etkin kaynaklar**
seçilebilir. BookOrbit `/search` aynı sağlayıcıdan Kitapyurdu, 1000Kitap ve
Kitapseç'i ortak süre bütçesiyle arar. Erişilemeyen kaynaklar varsa bulunan
kitaplar `partial: true` ile döner. Webde tek kaynak seçimi yalnız o kaynağı arar.

Kitapseç'ten başlık, yazar, yayınevi, sayfa sayısı, ISBN, açıklama ve kapak
okunur. Bu kaynakta doğrulanmayan yayın tarihi, dil veya çevirmen bilgileri
boş bırakılır. Başlığın sonundaki aynı yayınevi adı çıkarılır; kaynakta eksik
noktalama veya başka bilgiler uydurulmaz. Kapak ölçüleri gerçek dosyadan okunur.

Kitapseç kayıtlarının kimliği `kitapsec:<ISBN-13>` biçimindedir. ISBN kontrol
basamağı doğrulanır; geçerli ISBN taşımayan ürünler eklenmez. Yeniden başlatma
sonrasında `/book/kitapsec:<ISBN-13>` gerçek ISBN aramasını yeniden yapar.
URL eşleştirmesi yalnız bellekte tutulmaz. Mevcut `kitapyurdu:<id>` ve
`1000kitap:<id>` kayıtları ile `turkish-metadata` sağlayıcı anahtarı korunur.

Önce ISBN ile arama önerilir. Başlık/yazar sorguları kaynağın indeksine,
ilk sonuç sayfasına ve toplam süre bütçesine bağlıdır. Arama bütün kataloğu
taramaz; her kitap veya baskı için sonuç garantisi yoktur.

## Erişim yöntemi

2026-11-28 tarihinde gerçek HTML üzerinde doğrulanan yollar:

- [Kitapseç robots.txt](https://www.kitapsec.com/robots.txt)
- ISBN formu: `GET /Arama/index.php?a=<ISBN>`
- [Deneme kitabı](https://www.kitapsec.com/Products/Sehit-Holden-Kitap-955487.html)
- Kapaklar: sayfada bulunan `https://cdn.kitapsec.com/image/urun/...` adresleri.

HTML ve form Windows-1254 kullanır. Kitap alanları `.detayBilgiDivIc`,
sonuçlar `.Ks_ContentUrunList.urunListeleDiv`, açıklama `#tab1` ve ana kapak
`#dtyResimlerIc` alanından okunur. Önerilen ürün ve yayınevi logoları kapak
olarak kullanılmaz. Tahmini API, giriş veya CAPTCHA aşımı yoktur.

Ana sitenin robots.txt dosyası doğrulanamazsa arama durur. Kapak CDN'inde
robots.txt 404 yanıtı gözlendi. Yalnız bu sabit CDN için 404, bulunmayan
dosya olarak değerlendirilir; [RFC 9309 §2.3.1.3](https://www.rfc-editor.org/rfc/rfc9309.html#section-2.3.1.3)
bu davranışa izin verir. Açık robots yasağı, 401/403, 429, 5xx ve ağ hatası
bu istisnaya girmez. Kaynaklar arası yönlendirme yapılmaz. Önceki iki
kaynağın robots kuralları değiştirilmedi. Kapak en çok 5 MiB ve 20 milyon pikseldir.

Bu, bağımsız HTML adaptörüdür. Otomatik erişim ve içerik yeniden kullanımı için
açık izin doğrulanmış değildir. Kaynak metinler ve kapaklar proje lisansına
girmez; tam sayfalar veya kapak dosyaları yayın paketine eklenmez.

## Doğrulama kapsamı

Kullanıcı Azure VM'de robots, ISBN arama ve ürün sayfasının HTTP 200 döndüğünü
ve ISBN'in iki sayfada bulunduğunu bildirdi. Bu, yeni 0.4.1 konteynerinin
çalışma testi değildir; NAS derlemesi ve kullanıcı testi sıradaki adımdır.
Yerel otomatik ve canlı deneme sonuçları sürümün doğrulama JSON'unda kaydedilir.

NAS, mevcut Docker ağı/IP, mevcut Azure test konteyneri ve ters proxy
bu paket hazırlanırken değiştirilmedi. Genel kaynak paketi kişisel NAS
yapılandırması içermez. Özel NAS paketi ayrı hazırlanır ve yayımlanmamalıdır.
EPUB/KEPUB, kapak karşılaştırması ve EPUB 3 davranışları önceki sürümle aynı kalır.
