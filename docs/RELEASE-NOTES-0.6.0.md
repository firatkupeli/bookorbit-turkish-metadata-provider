# v0.6.0 — Künye: okuyucuya gönderim ve okunaklı tema

- Kobo'ya süreli kod / QR ile kitap aktarımı; kısa `/k` adresi, eski `/receive` uyumluluğu.
- İsteğe bağlı Gmail SMTP ile standart EPUB gönderimi; her dosya için 6 haneli,
  10 dakika geçerli, tek gönderimlik e-posta kodu.
- Açık / koyu mavi tema ve büyük yazı seçeneği.
- Tarih alanında kalıcı örnekler, takvim ve özgün saat / saat dilimi ayrıntısı.
- Güncellemede eski JS/CSS önbelleğinin karışmasını önleyen içerik özetli dosya adresleri.
- Koru/Kullan, kapak, EPUB 3 / KEPUB ve mevcut BookOrbit sağlayıcı bağlantısı korunur.

330 yerel otomatik test geçti. Kullanıcı NAS güncellemesini ve kendi testlerini
başarılı bildirdi. Gerçek Kindle cihaz teslimi ve fiziksel ARM64 testi doğrulanmadı.
GitHub Tests / Publish container sonuçları bu taslak hazırlanırken bekleniyor.

E-posta gönderimi varsayılan kapalıdır; kendi SMTP ayarlarınızla açılır.
Kod ve kitap postaları ortak kota kullanır. Kindle için sunucunun gönderen adresi
Amazon'da onaylı olmalıdır. SMTP kabulü cihaz teslimi anlamına gelmez.
Bazı EPUB 2 → KEPUB dönüşümlerindeki sıkı EPUBCheck uyumluluk sınırları sürer.

Kurulum: [README](../README.md) · [Gönderim](SENDING-0.6.0.md).
