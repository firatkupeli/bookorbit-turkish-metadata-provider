# v0.4.3 — Künye: tarih uyumluluğu ve açık hata mesajları

EPUB'daki saat ve saat dilimi içeren geçerli yayın tarihlerinin indirmeyi
engellemesi düzeltildi. Koru seçimi özgün tarih değerini korur.

- Metadata hatası ilgili alanı ve düzeltme nedenini belirtir.
- Geçersiz takvim, ISBN ve XML karakterleri reddedilmeye devam eder.
- Koru/Kullan, manuel kapak, EPUB 3, KEPUB ve BookOrbit araması korunur.
- 239 otomatik test başarılıdır; 1 mevcut TestClient eskime uyarısı vardır.

Kullanıcı NAS güncellemesini ve testlerini başarılı bildirdi; bu sınırlı bir
kullanıcı kabulüdür. GitHub CI ve imaj yayını bu taslak hazırlanırken bekleniyor.

Bilinen sınırlar:

- Reddit'teki özgün kitabın hatasının aynı nedenden kaynaklandığı doğrulanmadı.
- Kapak sayfasız bir EPUB'dan KEPUB üretilen ek denemede dönüştürücünün
  yardımcı sayfasında boş başlık EPUBCheck hatası görüldü. Bu ayrı mevcut
  davranış bu tarih düzeltmesinde değiştirilmedi.
- Kaynak erişimi ağa göre değişebilir; tüm kitap/cihazlar test edilmedi.

Kurulum ve sınırlamalar için README'ye bakın. Sürüm erken beta adayıdır.
