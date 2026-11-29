# 0.4.4 — Gün.ay.yıl yayın tarihleri

Durum: erken beta yayın adayı, 29 Kasım 2026. Henüz yayımlanmadı.

## Davranış

Kullan seçilen bir tarih, geçerli GG.AA.YYYY veya G.A.YYYY ise YYYY-MM-DD olarak
kaydedilir. Örnekler: 27.02.2025 → 2025-02-27, 3.5.2025 → 2025-05-03.
01.02.2025 açıkça gün.ay.yıl olarak yorumlanır: 2025-02-01.

Artık yıl denetlenir: 29.02.2024 kabul edilir; 29.02.2025, 31.02.2025 ve
29.02.1900 reddedilir. İki basamaklı yıllar ve eğik çizgili tarihler tahmin edilmez.
Yıl, yıl-ay, ISO tarih ve saat dilimi/hassasiyet içeren ISO tarih/saat desteği sürer.

Koru seçiliyken tarih dönüştürülmez. Sunucu özgün tarihi yüklenen EPUB'dan okur;
istemcinin özgün olduğunu iddia ettiği değere güvenmez. Bu değer takvim açısından
yeniden yazılmaz veya düzeltilmez. Diğer alanların boyut/XML/ISBN/dil kontrolleri sürer.

Web dışa aktarma isteği preserve_published_date boolean seçimini taşır. Eski
istemcilerde bu alan yoksa aynı tarih korunur, farklı yeni tarih doğrulanıp işlenir.
Webde Ctrl+F5 ile yeni arayüzü yükleyin. Genel BookOrbit API'si değişmedi.

## Doğrulama

276 test geçti; bir mevcut Starlette/httpx TestClient eskime uyarısı var.
37 yeni regresyon örneği EPUB 2/3 çıktısında ISO dönüşümünü, diğer kaynak dosyalarının
aynı kalmasını, Koru/Kullan ayrımını, geçersiz günleri ve eski istemcileri kapsar.
Ruff, JavaScript sözdizimi ve uv lock kontrolü geçti.

Gerçek yerel HTTP ve dönüştürme kontrolleri ayrı doğrulama kaydına yazılır.
Kullanıcı 0.4.4 NAS güncellemesini ve testlerini başarılı bildirdi. Bu sınırlı
kullanıcı kabulüdür; fiziksel cihaz ve tek tek biçim adımları bağımsız
doğrulanmadı. GitHub CI ve imaj yayını bu paket hazırlanırken bekleniyor.
Reddit'teki dosyanın tam tarih değeri henüz alınmadı; bu sürüm belgelenen
gün.ay.yıl girdilerini destekler.

Önceki 0.4.3 ek denemesinde kapak görseli olup kapak sayfası olmayan EPUB'dan
KEPUB üretilirken dönüştürücünün yardımcı sayfasında boş başlık EPUBCheck hatası
görülmüştü. Bu ayrı mevcut davranış bu tarih güncellemesinde değiştirilmedi.

## NAS testi

1. Mevcut proje ve aynı ağ/IP ile kaynaktan yeniden derleyin. Sürüm 0.4.4 olmalı.
2. Bir EPUB yükleyin. Yayın tarihine 27.02.2025 yazın, Kullan seçip indirin.
3. İndirilen dosyayı yeniden yükleyin; tarih 2025-02-27 olmalı.
4. 3.5.2025 ve 29.02.2024 değerlerini de deneyebilirsiniz.
5. 31.02.2025 Kullan seçiliyken hata vermeli; dosya üretilmemeli.
6. Özgün dosyayı tekrar yükleyin. Sağ tarafa farklı tarih yazıp Koru seçin;
   yalnız başka bir alanı değiştirerek indirin. Özgün tarih aynı kalmalı.
7. Aynı örnekle kapak, EPUB 3/KEPUB ve BookOrbit Search fresh kontrolü yapın.

Orijinal kitap dosyası korunur; çıktı ayrı dosyadır. Her kitap/cihaz için garanti
verilmez. NAS'a özel ZIP kişisel ayar içerir ve GitHub'a yüklenmez.
