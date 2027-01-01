# Künye — EPUB & KEPUB Atölyesi

[English](README.en.md)

Kitabını yükle, baskısını bul, alanlarda **Koru / Kullan** seç ve düzenlenen
EPUB veya Kobo KEPUB dosyanı indir. BookOrbit ile de çalışan bağımsız bir web editörü.

**0.15.0 sürüm adayı.** Okuyucu profilleriyle sayfalı kitap önizlemesi, ayrı Sağlık sekmesi ve Türkçe tipografi. [Sürüm notları](docs/RELEASE-NOTES-0.15.0.md)

## Kurulum yapmadan dene

**[Künye web demosunu aç](https://kunye.2zo.net).** EPUB veya KEPUB yükleyerek metaveri düzenlemeyi ve düzenlenmiş dosyayı indirmeyi deneyebilirsin.

## Hazır imajla kurulum

Docker kurulu bilgisayarında terminali aç ve şu tek komutu çalıştır:

```sh
docker run -d --name kunye -p 127.0.0.1:8080:8080 --init --read-only --tmpfs /tmp:rw,size=64m,mode=1777 --memory 512m --cap-drop ALL --security-opt no-new-privileges:true ghcr.io/firatkupeli/bookorbit-turkish-metadata-provider:0.15.0
```

**[Künye’yi aç](http://localhost:8080)** ve bir EPUB veya KEPUB seç. Docker imajı ilk çalıştırmada indirir. Web editörü için e-posta ayarları isteğe bağlıdır.

NAS’a kuruyorsan [Synology kurulum adımlarına geç](#synology-container-manager-ile).

**Otomatik arama.** Önce Kitapyurdu aranır. Eşleşme gelmezse Kitapseç denenir. Sonuçta kaynak ve varsa ISBN eşleşmesi görünür. İki kaynak da sonuç vermezse “Elle düzenlemeye devam et” ile kitabını tamamlayabilirsin. İndirilen kopyanın adı, örneğin `Sessiz Hasta-kunye.epub` olur.

**Open Library**, web editöründe ayrı bir kaynak olarak veya **Tüm kaynaklar** içinde seçilebilir. Farklı ISBN'li baskılar toplu aramada kontrol bekler.

### Synology Container Manager ile

1. **Container Manager → Proje → Oluştur** ekranında `kunye` adını ver ve yeni bir proje klasörü seç.
2. **docker-compose.yml dosyasını oluşturun** seçeneğini seçip aşağıdaki YAML’ı yapıştır.

   ```yaml
   services:
     turkish-metadata:
       image: ghcr.io/firatkupeli/bookorbit-turkish-metadata-provider:0.15.0
       restart: unless-stopped
       init: true
       read_only: true
       mem_limit: 512m
       tmpfs:
         - /tmp:rw,size=64m,mode=1777
       cap_drop: [ALL]
       security_opt:
         - no-new-privileges:true
       ports:
         - "8080:8080"
       # env_file:
       #   - ./.env
       logging:
         driver: json-file
         options:
           max-size: "5m"
           max-file: "2"
   ```

3. **İleri** ile kurulumu tamamla ve projeyi başlat. Aynı ağdaki bir cihazda `http://NAS_ADRESI:8080` adresini açıp `NAS_ADRESI` yerine NAS’ın mevcut IP adresini yaz.

Compose proje için bir bridge ağı oluşturur ve hazır imajı indirir. Web editörünü açmak için `.env` veya BookOrbit kurulumu gerekmez. NAS’ta `8080` doluysa port eşlemesini örneğin `"8088:8080"` yap ve tarayıcıda `8088` kullan.

Linux ve diğer Docker sunucularında da [compose.bridge.yaml](compose.bridge.yaml) dosyasını indirip `docker compose -f compose.bridge.yaml up -d` ile başlatabilirsin. Adreste sunucunun yerel IP’sini kullan.

Gmail veya Kindle gönderimini kullanacaksan proje klasöründe [örnek ayarlardan](.env.example) bir `.env` oluştur. [Gmail ayarlarını](#gmail-ve-tek-kullanımlık-kodla-gönderim) ekledikten sonra YAML’daki iki `env_file` satırını yorumdan çıkar ve projeyi yeniden oluştur.

### Yerel Docker Compose kurulumu

Web editörünü Docker’ın çalıştığı bilgisayarda açmak için sürüme ait Compose dosyasını indir ve başlat.

```sh
curl -fSLo compose.quickstart.yaml https://raw.githubusercontent.com/firatkupeli/bookorbit-turkish-metadata-provider/v0.15.0/compose.quickstart.yaml
docker compose -f compose.quickstart.yaml up -d
```

Tarayıcıda [localhost:8080](http://localhost:8080) adresini aç. Yerel ağdan erişim için yukarıdaki bridge örneğini kullanabilir veya bu Compose dosyasının `.env` ayarlarında `KUNYE_BIND_IP` ve `KUNYE_PORT` değerlerini belirleyebilirsin.

### Kaynaktan derleme

Yayın öncesinde denemek veya kodu değiştirmek için kaynakları aç. Dockerfile'ın bulunduğu klasörde:

```sh
docker build -t kunye:0.15.0-local .
docker run -d --name kunye-local -p 127.0.0.1:18095:8080 --init --read-only --tmpfs /tmp:rw,size=64m,mode=1777 --memory 512m --cap-drop ALL --security-opt no-new-privileges:true kunye:0.15.0-local
```

[Yerel kurulumu aç](http://localhost:18095). Sağlık kontrolü için aynı adresin sonuna `/healthz` ekle.

## Kitaplar, Düzenle ve Gönder

- **Kitaplar:** dosya yükleme, tam genişlikte liste, toplu kaynak araması ve hazır kitapları ZIP indirme.
- **Düzenle:** listeden açtığın kitabın baskısını bulma ve Koru/Kullan karşılaştırması.
- **Gönder:** seçili kitabı Kobo, e-posta veya Kindle'a gönderme.

Ortak üst şeritte seçili kitabın adı, kapağı, yazarı ve dosya adı görünür. Önceki/sonraki düğmeleriyle geçerken her kitabın düzenlemesi ve çıktı biçimi korunur. Bu üç sekme arasında gezinmek bekleyen e-posta kodunu silmez; başka dosya veya alıcı için yeni kod gerekir. [Kullanım rehberi](docs/THREE-TABS-0.10.0.md).

## Etiketler, sade karşılaştırma ve onarım

Kitabın mevcut etiketlerini gör, elle ekle/çıkar ve **Koru / Kullan** ile seç. Kaynaklardan yeni etiket getirilmez. Baskı seçince yalnız farklı alanlar görünür; **Tüm alanlar** ile aynı ve boş alanları da açabilirsin.

**Onarmayı dene**, desteklenen XHTML hatalarını ve tek bir hedefi bulunan kopuk bölüm bağlantılarını çalışma kopyasında düzeltir. Onarımın ardından kalan bulguları inceleyebilir veya **Onarımı geri al** ile özgün dosyaya dönebilirsin. Özgün dosyan ve metaveri/kapak seçimlerin korunur.

## EPUB Sağlığı

**Düzenle → EPUB Sağlığı** bölümünde hızlı kontrolü ve teknik puanı görebilirsin.
**Kitabı EPUBCheck ile denetle** çalışma kopyasının EPUB standardına uygunluğunu
ayrıca kontrol eder. Docker imajı EPUBCheck 5.4.0 ve Java ile gelir. Büyük
EPUB denetimleri için konteynere 512 MiB bellek ayır. [EPUB Sağlığı rehberi](docs/EPUB-HEALTH.md).

## Toplu kitap düzenleme

Birden fazla EPUB/KEPUB seç, ortak alanları belirle ve **Seçilenlerin bilgilerini bul** düğmesine bas. Aramalar sırayla yapılır. Yalnız tek tam ISBN eşleşmesi otomatik hazırlanır; diğer baskılar kontrolüne bırakılır. **Kapaklar varsayılan olarak korunur.**

Her kitabın bilgileri, kapak seçimi ve indirme biçimi kendisinde kalır. **Uygula ve sıradaki**, kitabı ZIP için hazırlar ve listedeki sıradaki kitabı açar. Listenin sonunda **Kitaplar** sekmesine döner. **Hazır olanları ZIP indir** ile seçilmiş hazır kitapları indir. Tek sorun kopuk bölüm bağlantılarıysa kitap ZIP'e dahil edilir ve bulgu listede görünür. Aynı adlı dosyalar numaralandırılır.

Kuyruk bu sekmede tutulur. İsteğe bağlı **Çalışmayı kaydet** ile özgün dosyaları, düzenlemeleri ve kapakları bu tarayıcıda saklayıp sonra devam edebilirsin. Otomatik kayıt yapılmaz; anahtarlar ve gönderim kodları kayda girmez. Kitap adı/yazar/dosya araması ve durum filtresi listeyi daraltır; toplu işlemler yalnız görünen seçili kitapları kapsar. **Yalnız boş alanları doldur** dolu veya elle düzenlediğin bilgileri korur. Gönder sekmesi yalnız seçili kitabı aktarır; her kitap için yeni e-posta kodu gerekir. [Akış ve sınırlar](docs/BATCH-0.9.0.md).

## BookOrbit’e bağlama

**Çalışan kurulumunu güncelliyorsan mevcut Compose dosyanı, ağını, sabit IP’ni
ve BookOrbit’te kayıtlı sağlayıcı adresini koru.**

Yeni bir ortak Docker ağı kurulumu için:

1. Yayın tamamlandığında iki yapılandırma dosyasını boş bir klasöre indir.

   ```sh
   curl -fSLo compose.yaml https://raw.githubusercontent.com/firatkupeli/bookorbit-turkish-metadata-provider/v0.15.0/compose.yaml
   curl -fSLo .env https://raw.githubusercontent.com/firatkupeli/bookorbit-turkish-metadata-provider/v0.15.0/.env.example
   ```

2. BookOrbit’in zaten kullandığı Docker ağının adını `.env` içine yaz:

   ```dotenv
   BOOKORBIT_NETWORK=MEVCUT_DOCKER_AGIN
   ```

3. Aynı klasörde başlat.

   ```sh
   docker compose -f compose.yaml up -d
   ```

4. BookOrbit → Settings → Metadata → Providers → **Add provider** ekranında
   adres olarak `http://turkish-metadata:8080` kullan. AUTH_TOKEN ayarladıysan
   aynı anahtarı BookOrbit’e de gir. Sağlayıcı etkinleştirildikten sonra metadata
   aramasında görünür. Otomatik kullanım için ilgili Field Rules’u ayrıca seç.

BookOrbit sağlayıcı anahtarı **turkish-metadata**. Birleşik aramada Kitapyurdu ve Kitapseç birlikte sorgulanır.

### Synology / sabit IP

Yeni kurulum için [compose.synology.yaml](compose.synology.yaml) ve [.env.synology.example](.env.synology.example) dosyalarını indir. Örnek ayar dosyasını `.env` olarak adlandır;
`BOOKORBIT_NETWORK` ve `PROVIDER_IPV4_ADDRESS` alanlarına kendi mevcut ağını ve
kullanılmayan IP’yi yaz. Container Manager’da proje klasöründe dosyaları açıp
`compose.synology.yaml` ile projeyi oluştur. Web ve BookOrbit adresi
`http://AYIRDIGIN_IP:8080` olur. [Synology rehberi](docs/SYNOLOGY.md).

Bir proje klasöründe otomatik seçilen **tek** Compose dosyası bırak veya komutta
`-f` ile açıkça seç. `compose.yaml` ile `docker-compose.yml` birlikteyse Docker
beklemediğin dosyayı seçebilir. Eski konteyner adını yeni projede tekrar kullanmak
isim çakışmasına yol açar. Mevcut kurulum için yeni proje açmak gerekmez.

## Seri, tarih ve kapak düzenleme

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

## Kobo’ya gönder

1. Kobo tarayıcısında Künye adresinin sonuna **`/k`** ekleyerek aç.
2. Telefonda QR’ı tara veya bilgisayarda kitabı düzenlediğin sayfanın
   **Kobo’ya gönder** bölümüne ekrandaki kodu yaz.
3. İndirme biçimini seç; KEPUB istiyorsan **Kobo KEPUB** seç.
4. Gönder’e bas. Kobo ekranında gelen kitabın **İndir** bağlantısına dokun.

Kod/oturum 10 dakika geçerli. Dosya geçici tutulur; süre dolunca veya oturumu
kapatınca silinir. `/receive` eski bağlantısı da çalışır. Bu akış bulut eşitlemesi
değildir. Kobo’nun sunucu adresine erişebilmesi gerekir.

## Gmail ve tek kullanımlık kodla gönderim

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

## Güncelleme

Yeni sürüm yayımlandığında mevcut Compose dosyanı kullan. `0.15.0` gibi tam sürüm etiketi kullanıyorsan `image` alanındaki etiketi hedef sürüme güncelle. İmajı `PROVIDER_IMAGE` ile seçtiysen bu değeri `.env` dosyasında güncelle. `0.15` etiketi, yeni bir `0.15.x` imajı yayımlandığında aynı seri içinde ilerler.

`compose.yaml` veya `docker-compose.yml` dosyasının bulunduğu proje klasöründe çalıştır.

```sh
docker compose pull
docker compose up -d
```

Kurulumda `-f` ile bir dosya seçtiysen güncellemede de aynı dosyayı ver. Yerel hızlı kurulum örneği aşağıda.

```sh
docker compose -f compose.quickstart.yaml pull
docker compose -f compose.quickstart.yaml up -d
```

Kendi ağ, IP ve e-posta ayarlarını koru.

## Sorun giderme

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

Kitapyurdu ve Kitapseç verileri, kaynakların erişim kuralları ve istek aralıkları gözetilerek okunur. 1000Kitap yalnız eski kayıtların kimlikle sorgulanması için kullanılabilir. Kaynak içeriğini yeniden kullanma izni doğrulanmadı. MIT lisansı proje kodunu kapsar. [Kaynak erişimi](docs/SOURCE_ACCESS.md)

API yolları `/healthz`, `/provider/info`, `/search`, `/book/{id}`. BookOrbit alanları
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
