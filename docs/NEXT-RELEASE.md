# Sonraki sürüm için notlar

Durum: **Planlandı; 0.4.4'te uygulanmadı.** Kullanıcı geri bildirimi, 29 Kasım 2026.

## Yayın tarihini elle düzenlemek daha anlaşılır olmalı

Alan doluyken placeholder görünmediği için biçim ipucu yalnız placeholder'a
bağlanmamalı. Kullanıcı örneğinde alan, tam ISO tarih/saat metni gösteriyordu:
`0101-01-01T00:00:00+00:00`.

Planlanan davranış:

- Alan boşken açık placeholder: `GG.AA.YYYY veya YYYY-MM-DD`.
- Alan doluyken de kalan somut yardımcı örnek: `Örn. 27.02.2025 veya 2025-02-27`.
- Elle girişin yanında takvimden seçim imkânı.
- Okunabilir kısa tarih gösterimi; tam özgün tarih/saat gerekirse ayrıntıda görülebilir.
- Biçim veya takvim hatası doğrudan tarih alanının yanında, kabul edilen örnekle gösterilir.

Kabul ölçütleri:

- 0.4.4'teki gün.ay.yıl ve ISO giriş desteği korunur.
- Koru seçiliyken tam özgün metadata, tarih hassasiyeti ve saat dilimi değişmez.
- Kullan ve açık düzenleme olmadan yalnız gösterim nedeniyle tarih yazılmaz.
- `0101` gibi sıra dışı yıllar güncel bir yıla otomatik tahmin edilmez. Kullanıcı
  özgün değeri inceleyip doğru tarihi kendisi seçebilir.
- Boş alan, dolu ISO tarih/saat, yalnız yıl, Türkçe tarayıcı, klavye ve dar ekranla sınanır.

Bu not bir tasarım kaydıdır; takvim seçimi veya yeni gösterim bu yayında varmış
gibi sürüm notlarına yazılmamalı. Uygulama önce ayrı önizleme/NAS testinden geçer.
