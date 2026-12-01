# v0.7.0 — Künye: seri düzenleme ve pratik gönderim

- Seri adı ve no, Koru/Kullan karşılaştırmasına eklendi; EPUB 2/3 ve KEPUB
  çıktılarında saklanır. Diğer koleksiyonlar korunur.
- E-postama gönder tek adres kullanır. Kindle'a gönder, okunabilir doğrulama
  adresi ve ayrı @kindle.com hedefi ister; hedef sunucuda da doğrulanır.
- Güneş düğmesi tema, küçük/büyük A düğmesi yazı boyutu seçer.
- Kobo `/k` ekranı küçültüldü; kod, QR, durum ve indirme alanları birlikte görünür.
- Türkçe/İngilizce README adım adım kurulumla yenilendi; bağımsız web kurulumu
  için compose.quickstart.yaml eklendi.
- Deneysel Babil kaynağı web ve birleşik BookOrbit aramasına eklendi.

Doğrulama: 364 yerel otomatik test başarılı. Seri içeren EPUB 3 örneği EPUBCheck'ten
hatasız geçti; indirilen KEPUB'da seri bilgisi ve Kobo işaretleri doğrulandı.
Kullanıcı Babil dışındaki NAS testlerinin geçtiğini bildirdi. Çalışma kodu bu
NAS paketindekiyle aynıdır. GitHub CI ve 0.7.0 imaj yayını bu hazırlıkta bekleniyor.

## Bilinen sınırlar

- **Babil deneysel:** yerel canlı test başarılıydı; kullanıcı NAS'ta çalışmadığını
  bildirdi. Hata yanıtı bilinmediğinden neden belirlenmedi ve IP engeli doğrulanmadı.
  Tek kaynakta Kitapyurdu/Kitapseç veya elle düzenleme kullanılabilir. Birleşik
  arama, kaynak hatasında bulunan sonuçları kısmi olarak döndürür; bu durum önbelleğe alınmaz.
- Gerçek Kindle cihazına teslim ve fiziksel ARM64 çalışma testi doğrulanmadı.
  SMTP kabulü cihaz teslim onayı değildir.
- Önceden kaydedilen bazı EPUB 2 → KEPUB sıkı EPUBCheck uyumluluk sınırları bu
  sürümde çözülmüş sayılmaz. Tek başarılı EPUB 3 örneği tüm dosyalar için garanti değildir.

Mevcut BookOrbit sağlayıcı anahtarı ve API yolları korunur. Güncellemede kendi
Compose ağ/IP ve özel .env ayarlarınızı koruyun; yeni Gmail anahtarı gerekmiyor.
E-posta varsayılan olarak kapalıdır. Kendi SMTP hesabınızla açılır.
[Kurulum](../README.md) · [Babil incelemesi](https://github.com/firatkupeli/bookorbit-turkish-metadata-provider/blob/v0.7.0/docs/BABIL.md).
