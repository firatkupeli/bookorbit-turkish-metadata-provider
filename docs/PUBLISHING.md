# 0.4.4 yayın hazırlığı

Kullanıcı NAS güncellemesini ve testlerini başarılı bildirdi. Temiz genel dosyalar
GitHub'a yüklenip Tests doğrulanır. Sonra v0.4.4 Pre-release ve Publish container
işlemi yapılır. Oturumsuz indirme kontrolünden sonra Azure güncellenir.
Bu paket hazırlanırken 0.4.4 CI/imaj yayını henüz yapılmadı.
Özel NAS ZIP'i, kişisel ağ/IP içeren YAML ve gerçek env GitHub'a yüklenmez.
[Sürüm notları](RELEASE-NOTES-0.4.4.md), [sonraki sürüm notu](NEXT-RELEASE.md).

Son doğrulanan yayımlanmış sürüm 0.4.3:
[Tests](https://github.com/firatkupeli/bookorbit-turkish-metadata-provider/actions/runs/46263527421),
[Publish container](https://github.com/firatkupeli/bookorbit-turkish-metadata-provider/actions/runs/46263861409).
Bu önceki sonuçlar 0.4.4'ün testi yerine geçmez.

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
