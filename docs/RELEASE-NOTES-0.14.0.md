# Künye 0.14.0

- **Güncelleme durumu** üst bölümde görünür. Yeni sürüm bildirimi yayımlanan
  sürümün Docker imajı hazır olduğunda çıkar.
- **EPUB Sağlığı** hızlı denetim bulgularını, teknik puanı ve EPUBCheck sonucunu
  gösterir. Çalışma kopyası ve hazırlanmış EPUB ayrı ayrı denetlenebilir.
- **Gelişmiş onarım** dipnotun hedefini dönüş bağlantısından doğrulayabilir.
  Onarımdan önceki ve sonraki bulguları karşılaştırabilir, onarımı geri alabilirsin.
- Docker imajı **EPUBCheck 5.4.0** ve **Temurin Java 21** içerir.
  [EPUB Sağlığı rehberi](EPUB-HEALTH.md).

## Güncelleme

Mevcut Compose yapılandırmanda imaj etiketini `0.14.0` olarak güncelle. Büyük
EPUB’lar için `mem_limit: 512m` kullan. Kendi `.env` dosyan ve BookOrbit
bağlantın mevcut kurulumdan okunur.
