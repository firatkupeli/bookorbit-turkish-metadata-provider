# Künye — EPUB & KEPUB Atölyesi

[English](README.en.md)

Kitabını yükle, baskısını bul, alanlarda **Koru / Kullan** seç ve düzenlenen
EPUB veya Kobo KEPUB dosyanı indir. BookOrbit ile de çalışan bağımsız bir web editörü.

**0.7.0 / erken beta sürüm adayı:** Babil, seri adı/no, ayrı e-posta ve Kindle
akışları, güneş ve A/A görünüm düğmeleri, kompakt Kobo `/k` ekranı.
[Sürüm notları](docs/RELEASE-NOTES-0.7.0.md).

**Babil deneysel:** yerel canlı arama ve kapak denemesi geçti; kullanıcı NAS'ta
Babil'in çalışmadığını bildirdi. Hata çıktısı olmadığından neden belirlenmedi;
IP engeli olduğu doğrulanmadı. Diğer NAS testleri kullanıcı tarafından başarılı
bildirildi. Kitapyurdu / Kitapseç veya elle düzenleme kullanılabilir.

**Doğrulama:** 364 yerel otomatik test geçti. Yayın kodu NAS test paketindekiyle
aynıdır. GitHub Tests, yeni imaj yayını ve gerçek Kindle teslimi ayrıca doğrulanır.
[Test kapsamı](docs/publication-verification-0.7.0.json).

## 1. Gerekenler

- Docker Engine veya Docker Desktop ve Docker Compose v2.
- Konteyner için 256 MiB bellek; EPUB işlemleri geçici bellekte yapılır.
- Kaynaklara erişebilen internet bağlantısı. Kaynak erişimi IP’ye göre değişebilir.
- Web editörü için BookOrbit kurulumu gerekmez.

## 2. Hızlı kurulum — yalnız web editörü

1. [Releases](https://github.com/firatkupeli/bookorbit-turkish-metadata-provider/releases)
   sayfasından kullanacağın sürümün kaynak ZIP’ini indir ve boş bir klasöre çıkar.
   Etiket henüz yoksa depo sayfasında **Code → Download ZIP** ile güncel kaynakları al.
   Terminali `Dockerfile` ve `compose.quickstart.yaml` bulunan klasörde aç.
2. Başlat:

   ```sh
   docker compose -f compose.quickstart.yaml up -d --build
   ```

3. Sağlığı kontrol et:

   ```sh
   curl -fsS http://127.0.0.1:8080/healthz
   ```

4. Tarayıcıda **http://localhost:8080** aç. Bir EPUB/KEPUB yükle; kaynak seç,
   baskıyı ara ve değişecek alanlarda **Kullan** seç. **Uygula ve indir** yeni
   dosya oluşturur; orijinal dosyanın üzerine yazmaz.

Bu hızlı kurulum varsayılan olarak yalnız aynı bilgisayardan erişilir. Başka bir
bilgisayar/NAS üzerinden açacaksan aynı klasörde `.env` oluştur ve şunları ekle:

```dotenv
KUNYE_BIND_IP=0.0.0.0
KUNYE_PORT=8080
```

Ardından aynı başlatma komutunu tekrar çalıştır ve `http://SUNUCU_ADRESI:8080`
aç. `0.0.0.0` dinleme adresidir; tarayıcıya sunucunun gerçek adresi yazılır.
İnternet erişimi için mevcut HTTPS ters vekilini kullan. SMTP bilgileri tarayıcıya gönderilmez.

## 3. BookOrbit’e bağlama

**Çalışan kurulumunu güncelliyorsan mevcut Compose dosyanı, ağını, sabit IP’ni
ve BookOrbit’te kayıtlı sağlayıcı adresini koru.** `compose.quickstart.yaml`,
mevcut macvlan kurulumunun yerine konmaz.

Yeni bir ortak Docker ağı kurulumu için:

1. `.env.example` dosyasını `.env` olarak kopyala.
2. BookOrbit’in zaten kullandığı Docker ağının adını `.env` içine yaz:

   ```dotenv
   BOOKORBIT_NETWORK=MEVCUT_DOCKER_AGIN
   ```

3. Kaynak klasöründe başlat:

   ```sh
   docker compose -f compose.yaml up -d --build
   ```

4. BookOrbit → Settings → Metadata → Providers → **Add provider** ekranında
   adres olarak `http://turkish-metadata:8080` kullan. AUTH_TOKEN ayarladıysan
   aynı anahtarı BookOrbit’e de gir. Sağlayıcı etkinleştirildikten sonra metadata
   aramasında görünür. Otomatik kullanım için ilgili Field Rules’u ayrıca seç.

Sağlayıcı anahtarı **turkish-metadata** ve API yolları korunur. BookOrbit araması
Kitapyurdu, Kitapseç ve Babil’i birlikte sorgular. Web editöründe tek kaynak veya
**Tüm kaynaklar** seçilebilir. Bir kaynak erişilemiyorsa diğer sonuçlar kısmi
sonuç işaretiyle gösterilir. Babil deneysel kaynaktır; seri numarası tahmin edilmez.

### Synology / sabit IP

Yeni kurulumda `.env.synology.example` dosyasını `.env` olarak kopyala;
`BOOKORBIT_NETWORK` ve `PROVIDER_IPV4_ADDRESS` alanlarına kendi mevcut ağını ve
kullanılmayan IP’yi yaz. Container Manager’da proje klasöründe dosyaları açıp
`compose.synology.yaml` ile projeyi oluştur. Web ve BookOrbit adresi
`http://AYIRDIGIN_IP:8080` olur. [Synology rehberi](docs/SYNOLOGY.md).

Bir proje klasöründe otomatik seçilen **tek** Compose dosyası bırak veya komutta
`-f` ile açıkça seç. `compose.yaml` ile `docker-compose.yml` birlikteyse Docker
beklemediğin dosyayı seçebilir. Eski konteyner adını yeni projede tekrar kullanmak
isim çakışmasına yol açar. Mevcut kurulum için yeni proje açmak gerekmez.

## 4. Seri, tarih ve kapak düzenleme

- **Seri adı / Seri no:** elle gir veya kaynaktaki öneriyi kullan. Örnek sıra:
  `1`, `2`, `1.5`. Seri numarası kullanıyorsan seri adını da gir. Koru, mevcut
  kaydı saklar. EPUB 2’de Calibre seri bilgisi; EPUB 3’te koleksiyon ve sıra
  bilgisi de yazılır. Diğer koleksiyonlar korunur.
- **Tarih:** `27.02.2025`, `2025-02-27`, `2025-02` veya `2025`; takvim de var.
  Koru, özgün tarih/saat bilgisini aynen saklar.
- **Kapak:** kaynak kapağı veya yüklediğin JPG/PNG. İki kapağın piksel ölçüleri
  gösterilir. En fazla 5 MiB. Mevcut kapak sayfası güncellenir.
- **Biçim:** orijinal EPUB/KEPUB’u koru veya EPUB’u Kobo KEPUB’a dönüştür.
  EPUB 3 yükseltmesi isteğe bağlıdır. Dosya kontrol raporunu inceleyebilirsin.
- Güneş simgesi açık/koyu temayı, küçük/büyük **A** düğmesi yazı boyutunu değiştirir.
  Tercihler aynı tarayıcıda saklanır.

## 5. Kobo’ya gönder

1. Kobo tarayıcısında Künye adresinin sonuna **`/k`** ekleyerek aç.
2. Telefonda QR’ı tara veya bilgisayarda kitabı düzenlediğin sayfanın
   **Kobo’ya gönder** bölümüne ekrandaki kodu yaz.
3. İndirme biçimini seç; KEPUB istiyorsan **Kobo KEPUB** seç.
4. Gönder’e bas. Kobo ekranında gelen kitabın **İndir** bağlantısına dokun.

Kod/oturum 10 dakika geçerli. Dosya geçici tutulur; süre dolunca veya oturumu
kapatınca silinir. `/receive` eski bağlantısı da çalışır. Bu akış bulut eşitlemesi
değildir. Kobo’nun sunucu adresine erişebilmesi gerekir.

## 6. Gmail ve tek kullanımlık kodla gönderim

Gmail hesabında iki adımlı doğrulamayı aç ve Google’dan bir [uygulama şifresi](https://support.google.com/accounts/answer/185833)
oluştur. Normal Google şifreni kullanma. `.env` dosyana şunları yaz:

```dotenv
MAIL_ENABLED=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_STARTTLS=true
SMTP_USERNAME=senin-adresin@gmail.com
SMTP_PASSWORD=GOOGLE_UYGULAMA_SIFREN
SMTP_FROM=senin-adresin@gmail.com
MAIL_CODE_ENABLED=true
MAIL_DAILY_LIMIT=20
```

`.env` dosyanı GitHub’a yükleme. Mevcut diğer `.env` ayarlarını koru. Değişikliği
uygulamak için **kullandığın Compose dosyasıyla** yeniden oluştur:

```sh
docker compose -f compose.quickstart.yaml up -d --force-recreate
```

Ortak ağda `-f compose.yaml`, Synology’de mevcut proje dosyanı kullan.
Yalnız yeniden başlatmak değişen ortam ayarlarını yüklemez.

- **E-postama gönder:** okuyabildiğin tek e-posta adresini yaz. Kod o adrese
  gelir; doğrulayınca kitap da aynı adrese gönderilir.
- **Kindle’a gönder:** kod için okuyabildiğin e-postayı, kitap için Amazon
  hesabındaki `@kindle.com` adresini yaz. Künye’nin SMTP göndericisini Amazon’un
  **Approved Personal Document E-mail List** listene ekle. Standart EPUB gönderilir;
  KEPUB gönderilmez. SMTP kabulü, Kindle cihazına teslim onayı değildir.
- Her dosya için yeni kod gerekir. Dosya, hedef veya seçilen alanlar değişirse
  yeniden kod al. Kod 10 dakika ve en fazla 5 yanlış deneme için geçerlidir.
- Günlük sınır kod ve kitap postalarını birlikte sayar. Varsayılan 20.
  Yönetici anahtarıyla özel gönderim ayrı ve isteğe bağlıdır.

## 7. Güncelleme, durdurma ve sorun giderme

Kaynak güncellemesinde yeni dosyaları mevcut klasöre yerleştir; kendi `.env` ve
Compose ağ/IP ayarlarını koru. Sonra mevcut dosyanla:

```sh
docker compose -f compose.quickstart.yaml up -d --build
docker compose -f compose.quickstart.yaml logs --tail=50
docker compose -f compose.quickstart.yaml stop
```

v0.7.0 **Publish container başarılı olduktan sonra** `.env` içinde `PROVIDER_IMAGE` değerini
`ghcr.io/firatkupeli/bookorbit-turkish-metadata-provider:0.7.0` yapabilir ve kaynak
derlemeden `docker compose -f compose.quickstart.yaml pull` ardından
`docker compose -f compose.quickstart.yaml up -d --no-build` çalıştırabilirsin.

| Sorun | İlk kontrol |
| --- | --- |
| Port dolu | `.env` içinde KUNYE_PORT değiştir; ters vekil hedefini kontrol et |
| Kaynak 403 / 406 | Diğer kaynak veya elle düzenleme; erişim engeli atlatılmaz |
| Kaynak kısmen yanıtlıyor | Diğer sonuçları kullan veya biraz sonra yeniden ara |
| Posta kapalı | `.env`, MAIL_ENABLED / MAIL_CODE_ENABLED ve yeniden oluşturma |
| Kod geldi, kitap yok | Alıcı, spam, SMTP gönderilenler ve Kindle gönderen onayı |
| Eski arayüz | Sayfayı Ctrl+F5 ile yenile |
| Konteyner adı çakışıyor | Aynı adı kullanan eski projeyi kontrol et |

## Kaynaklar, API ve geliştirme

Kitapyurdu ve Kitapseç kendi HTML sayfalarından; Babil, sitesinin anonim katalog
uçlarından okunur. Robots kuralları ve en belirgin yol kuralı uygulanır; istekler
aralıklıdır. 1000Kitap yeni aramalarda yoktur, eski kayıt kimlikleri için yalnız
lookup sürer. Kaynak içeriğini yeniden kullanma izni doğrulanmadı; MIT proje
koduna aittir. [Kaynak erişimi](docs/SOURCE_ACCESS.md) · [Babil incelemesi](docs/BABIL.md).

API: `/healthz`, `/provider/info`, `/search`, `/book/{id}`. BookOrbit alanları:
`title`, `authors`, `description`, `cover`, `publisher`, `pages`, `languageCode`,
`publishedYear`, `publishedDate`, `isbn13`/`isbn10`; kaynakta varsa `series`.
Çevirmenler ayrı `translators` uzantısıdır. Tam ISBN eşleşmesi aranır, eksik
bilgiler uydurulmaz. [Sözleşme kontrolcüsü](tools/conformance/main.go).

```sh
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
ruff check .
python tools/prepare_release.py --check-only
```

Lisans: [MIT](LICENSE). [Üçüncü taraf bildirimleri](THIRD_PARTY_NOTICES.md).
