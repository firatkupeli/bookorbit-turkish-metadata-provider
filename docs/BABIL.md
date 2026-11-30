# Babil kaynağı — 0.7.0

30 Kasım 2026. [Babil](https://babil.com/) sitesinin kendi yayımladığı
istemcide kullanılan anonim katalog yolları incelendi:

- `/catalog-api/storefront-books?keyword=...&page=1&pageSize=...`
- `/catalog-api/books/{uuid}`
- Kapak: kaydın `/bucket/bookCovers/download/...` yolu, `/catalog-api` altında.

Başlık, yazar, çevirmen, yayınevi, ISBN, sayfa, yıl, dil ve gerçek açıklama okunur.
`aiSummary` kullanılmaz. `seriesList` içindeki ad varsa aktarılır; sıra tahmin edilmez.
Kayıt kimliği UUID’nin tersine çevrilebilir base64url gösterimidir (28 karakter).
Kaydedilen BookOrbit kimliği yeniden başlatma sonrası da çözülebilir.

[robots.txt](https://babil.com/robots.txt) içindeki `/ara?` yasağına uyulur;
sorgulu HTML arama sayfası kullanılmaz. Katalog yolları incelemede engelli değildi.
En uzun eşleşen yol uygulanır; eşitlikte Allow kazanır. Robots erişilemezse istek
durur. Hesap çerezleri, özel yönetim uçları veya engel aşımı kullanılmaz.

Kapak URL’si kalıcı katalog adresidir. Geçici S3 yönlendirmesi yalnız
`mindbricks-babil-eu.s3.eu-central-1.amazonaws.com` sunucusunun HTTPS
`/catalog/book-covers/` JPG/PNG yolları için izlenir. İmzalı URL metadata’ya
kaydedilmez. Görsel boyutu ve türü sınırlandırılır.

Canlı denemede ISBN `9786258590449` bir kayıt döndürdü, dil `tr` oldu ve
529 × 786 JPEG kapak indirildi. Bu tek örnek geliştirici bilgisayarından denendi;
Azure/NAS erişimi ve her kitap için sonuç garantisi değildir. Belgelenmiş üçüncü
taraf API sözleşmesi ve içerik kullanım izni doğrulanmadı. Robots içerik lisansı değildir.

## NAS kabulündeki açık sorun

Kullanıcı 0.7.0 NAS denemesinde Babil'in çalışmadığını, diğer testlerin geçtiğini
bildirdi. HTTP yanıtı veya ayrıntılı hata henüz alınmadı. Sorunun IP engeli,
ağ erişimi veya kaynak davranışından hangisi olduğu belirlenmedi. Kaynak bu
sürümde deneysel olarak kalır; uygulama kodunda yeni bir erişim yöntemi eklenmedi.
