# 0.4.3 — Metadata doğrulama düzeltmesi

Durum: **erken beta yayın adayı**, 29 Kasım 2026. Henüz yayımlanmadı.

## Doğrulanan sorun

0.4.2, `2020-01-01T00:00:00Z` veya `2020-01-01T00:00:00+00:00` tarihli
bir EPUB'u okur (HTTP 200), ancak bu değer korunduğunda dışa aktarmayı
genel bir metadata hatasıyla reddeder (HTTP 422). Bu durum sentetik bir EPUB'da
yeniden üretildi. [EPUB 3.3 yayın tarihi](https://www.w3.org/TR/epub-33/#sec-opf-dcdate)
tarih/saat değerine izin verir.

Reddit'te bildirilen asıl kitabın alanları veya dosyası alınmadı; o bildirimin
aynı tarihten kaynaklandığı henüz doğrulanmadı.

## Değişiklik

Geçerli ISO tarih/saat değerleri takvim, saat ve saat dilimi açısından denetlenir.
Kaynak tarihin metni kesilmez veya yeniden biçimlendirilmez. Yıl, yıl-ay ve tam
tarih desteği sürer. Var olmayan gün/saat ve yanlış saat dilimleri reddedilir.

Dışa aktarma hatasında ilgili alan gösterilir. Örnekler:

- `ISBN: ISBN kontrol basamağı geçersiz.`
- `Yayın tarihi: Takvimde geçerli bir tarih ve saat girin.`
- `Dil kodu: Dil kodunu tr veya tr-TR gibi yazın.`

Hata yanıtı girilen metadata değerlerini içermez. API hata kodu `invalid_epub`
olarak korunur. Kaynak araması, sağlayıcı kimliği, kitap kimlikleri, erişim
kontrolleri ve mevcut BookOrbit uçları değiştirilmedi.

## Test kapsamı

239 otomatik test, Ruff, JavaScript sözdizimi ve kilit dosyası kontrolü geçti.
Yeni 30 regresyon örneği EPUB 2/3'te tarih hassasiyeti ve saat diliminin korunmasını,
yayıncı değiştirilirken diğer kaynak dosyalarının aynı kalmasını, bozuk takvim
değerlerinin reddini ve ISBN/tarih/dil/başlık/kişi/açıklama hata mesajlarını kapsar.

Kullanıcı 0.4.3 NAS güncellemesini ve testlerini başarılı bildirdi. Bu sınırlı
kullanıcı kabulüdür; tek tek kitap/biçim ve fiziksel cihaz adımları bağımsız
doğrulanmadı. GitHub CI ve imaj yayını bu paket hazırlanırken bekleniyor.
Tam EPUBCheck ve BookOrbit uygunluk sonuçları doğrulama kaydında ayrı
belirtilir; önceki sürümün sonucu bu sürüm için kullanılamaz.

Gerçek yerel HTTP sunucusunda tarihli deneme EPUB'u dışa aktarılıp yeniden
okundu; tarih ve diğer kitap kaynakları korundu. Özgün kapak sayfalı deneme
EPUB'u, düzenlenmiş EPUB ve gerçek WASM dönüşümlü KEPUB, EPUBCheck 5.4.0'da
0 hata / 0 uyarı aldı. Bunlar sentetik örneklerdir; bildirilen Reddit kitabı değildir.

Ek denemede, kapak görseli olup kapak sayfası olmayan EPUB'dan KEPUB üretildiğinde
mevcut dönüştürücünün yardımcı sayfasında boş başlık nedeniyle bir EPUBCheck
hatası görüldü. Bu ayrı dönüştürücü davranışı bu tarih düzeltmesinde değiştirilmedi.

## NAS kullanıcı testi

1. Aynı proje ve mevcut ağ/IP ile kaynaktan yeniden derleyin. Sağlık kontrolü
   ve BookOrbit sağlayıcısı 0.4.3 göstermeli.
2. Bir EPUB yükleyin. Önce alanları Koru'da bırakıp indirin.
3. Yayın tarihi `2020-01-01T00:00:00Z` olan sentetik deneme kitabında yalnız
   yayınevini değiştirip indirin. Yeniden yükleyince tarih aynen görünmeli.
4. Dil koduna `tr_TR` yazıp Kullan seçin. İndirme ilgili alanı belirtmeli.
   `tr-TR` olarak düzeltince indirme başarılı olmalı.
5. Mevcut kapak, manuel kapak, EPUB 3 ve KEPUB akışını bir örnekle deneyin.
6. BookOrbit'te tek kitapta Search fresh deneyin. Kaynak erişiminin ağdan
   etkilenmesi bu metadata düzeltmesinden ayrı değerlendirilir.

Orijinal EPUB dosyası korunur; çıktı yeni dosyadır. Kapsamlı cihaz/kitap
uyumluluğu garanti edilmez. Özel NAS paketi kişisel ayar içerdiğinden GitHub'a
yüklenmez; genel kaynak paketi ayrı tutulur.
