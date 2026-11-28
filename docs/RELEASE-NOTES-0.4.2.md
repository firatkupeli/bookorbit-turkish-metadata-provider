# v0.4.2 — Künye: Koru/Kullan karşılaştırması

Künye'nin EPUB/KEPUB editörü, mevcut ve önerilen bilgileri aynı ekranda
karşılaştırıp seçilen değişikliklerle dosya indirmeyi sağlar.

- Her bilgi alanı ve kapak için **Koru / Kullan**.
- **Boşları doldur**, **Tümünü kullan**, farklı alanlar filtresi ve sabit değişiklik özeti.
- **Uygula ve EPUB/KEPUB indir**: çıktı hazırlanır, kontrol edilir ve indirilir;
  orijinal dosya korunur. Kontrol raporu sayfada kalır.
- Manuel JPG/PNG kapak yükleme, gerçek görsel ölçüleri ve isteğe bağlı EPUB 3 yükseltmesi.
- Kitapseç hem web arayüzünde hem BookOrbit'in ortak aramasında.
- Yeni aramalar Kitapyurdu ve Kitapseç'i kullanır. 1000Kitap arama ve kaynak
  seçiminden çıkarıldı; eski BookOrbit kimlikleri için kayıt erişimi korunur.
- BookOrbit sağlayıcı anahtarı, API adresleri ve mevcut kayıt kimlikleri korunur.

## Doğrulama

209 otomatik test, Ruff, JavaScript sözdizimi ve bağımlılık kilidi kontrolleri geçti.
Tarayıcıdan indirilen örnek EPUB 3 ve KEPUB dosyaları EPUBCheck 5.4.0 kontrolünde
0 hata / 0 uyarı aldı. Kullanıcı NAS güncellemesini ve testlerini başarılı
olarak bildirdi; bu sınırlı kullanıcı kabul testidir.

GitHub Actions ve imaj yayını bu taslak hazırlanırken henüz çalışmadı. Yayın
tamamlanınca bunların sonuçlarını ayrıca kontrol edin. Resmi BookOrbit uygunluk
aracı yerelde Windows uygulama denetimi nedeniyle çalıştırılamadı; Ubuntu CI'da çalışır.
Fiziksel ARM64 ve Kobo testi bağımsız olarak doğrulanmadı.

## Bilinen sınırlar

- Bazı ISBN aramalarında kitap adı ve yazar da gerekir. Kaynağın ilk sonuç
  sayfası, erişim kuralları ve toplam süre bütçesi kapsamı sınırlar.
- Kitapseç'te doğrulanmayan tarih, dil veya çevirmen bilgileri boş bırakılır.
  BookOrbit çevirmen uzantısını henüz içe aktarmaz.
- Kaynaklar bulut/veri merkezi IP'lerine erişimi reddedebilir. Açık erişim
  engelleri veya CAPTCHA aşılmaz.
- Bu bağımsız bir HTML adaptörüdür. Açıklama/kapakların yeniden kullanımı için
  açık izin doğrulanmadı; MIT yalnız proje kodunu kapsar.

Kurulum ve Field Rules için README'ye; ayrıntılı test kapsamı için
[0.4.2 rehberine](COMPARE-0.4.2.md) bakın. Kişisel NAS paketini yayımlamayın.
