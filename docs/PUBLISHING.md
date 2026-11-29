# 0.6.0 yayın hazırlığı

Kullanıcı NAS güncellemesini ve kendi testlerini başarılı bildirdi. Kabul edilen
çalışma kodu değiştirilmeden temiz GitHub paketi hazırlandı; yalnız yayın belgeleri
yenilendi. Gerçek Kindle cihazı ile teslim testi henüz doğrulanmadı.
Önce kaynaklar, env örnekleri ve test.yml yüklenir. Son commit için Tests başarılı
olduktan sonra v0.6.0 etiketiyle Pre-release hazırlanır. Publish container içindeki
verify/test ve publish başarılı olmalı; ardından GHCR 0.6.0 oturumsuz indirme
denenir. Azure güncellemesi en son yapılır. Eski etiketler taşınmaz.

Bu paket hazırlanırken GitHub main ve son yayımlanan sürüm 0.4.4'tür. 0.5.0 yalnız
NAS adayında denendi; araya ayrı bir GitHub sürümü çıkarmak gerekmez.
0.6.0 CI/imaj yayını ve oturumsuz indirme henüz yapılmadı. Özel NAS ZIP'i,
kişisel Compose ve gerçek .env GitHub'a yüklenmez.
[Sürüm notları](RELEASE-NOTES-0.6.0.md) · [Gönderim kurulumu](SENDING-0.6.0.md).

## Kaynak paketi oluşturma

```sh
python tools/prepare_release.py --check-only
python tools/prepare_release.py
```

Bu komutlar yerel ZIP üretir; GitHub veya GHCR'a yükleme yapmaz.
Araç yalnız izin verilen kaynak dosyalarını toplar, seçili özel adres/anahtar
desenlerini denetler ve `dist` altında kaynak ZIP'i ile SHA-256 dosyası oluşturur.
ZIP içindeki `RELEASE-MANIFEST.json` dosya özetlerini içerir.
.env, sanal ortam, önbellekler, eski arşivler ve yerel Compose override dosyaları
pakete alınmaz. Taramalar kapsamlı sır/güvenlik denetimi sayılmaz.

GitHub'a dosya yüklerken ZIP'i ayrı boş klasöre çıkarın ve proje kökünün
**dosyalarını** yükleyin. `.github`, `.gitignore` ve env örnekleri dahil
olmalıdır. Gerçek .env ve eski NAS arşivlerini eklemeyin.
Manifest bir dosya anlık görüntüsünü tarif eder; belgeler değiştirildiğinde
manifest de birlikte yenilenmelidir.

## Sonraki sürümü yayımlama

1. Uygulama, proje, Compose/env varsayılanları ve `uv.lock` sürümlerini
   uyumlu güncelleyin; testleri ve kaynak erişim/koşul incelemesini tamamlayın.
2. Değişiklikleri yükleyip GitHub Actions **Tests** sonucunun başarılı
   olmasını bekleyin.
3. Yeni uygulama sürümüyle eşleşen, başında `v` olan yeni etiket oluşturun.
   Mevcut sürüm etiketlerini başka commit'lere taşımayın.
4. Etiket testleri tekrar çalıştırır; **Publish container** amd64 ve arm64
   imajlarını GHCR'a gönderir. Tam sürüm imaj etiketini kullanın;
   bu iş akışı `latest` etiketi üretmez.
5. Paket görünürlüğünü ve oturumsuz indirmeyi kontrol edin.
   Public depo, paket görünürlüğünü tek başına garanti etmez.
6. Release notlarını test kapsamı ve bilinen sınırlarla yazın.
   Erken beta sürümünü Pre-release olarak işaretleyin.
   ARM64 build/indirme, fiziksel cihaz çalışma testi olarak sunulmamalıdır.
7. İsteğe bağlı kaynak ZIP'i ve SHA-256 dosyasını Release'e ekleyin.
   Kurulum belgelerini ve manifesti birlikte güncelleyin.

İş akışı otomatik `GITHUB_TOKEN` ile çalışır; depoya kişisel erişim
tokenı eklemek gerekmez. `packages: write` yalnız yayın işine verilmiştir.
Başka hesaba fork edilirse GHCR adresi o hesabın/deponun adıyla oluşur;
yukarıdaki adres bu projeye aittir.

BookOrbit resmi sağlayıcı kataloğuna ekleme ayrı bir katkıdır.
Bu yayın işlemi kataloğa otomatik kayıt oluşturmaz.

Kaynaklar:
[BookOrbit yayın rehberi](https://github.com/bookorbit/bookorbit/blob/54cba36e0914f307e2c9d82571d04e626f1586e1/docs/BUILDING_METADATA_PROVIDERS.md),
[GitHub Container registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry),
[GitHub Actions ile imaj yayını](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images).
