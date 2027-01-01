# Sürüm notları

## 0.15.0

- Sayfalı kitap önizlemesi Genel, Kobo ve Kindle profillerini, ayarlanabilir yazı boyutunu ve sayfa temasını destekler.
- Sağlık sekmesi çalışma kopyasının ve hazırlanan çıktının teknik raporlarını, onarımı ve EPUBCheck’i bir araya getirir.
- Türkçe tipografi, seçilebilir önce–sonra önerileri ve geri alma sunar. Olası OCR bölünmeleri ve sayfa numaraları incelemeye ayrılır.

## 0.14.0

- Güncelleme durumu, yeni sürümün hazır Docker imajını kontrol eder.
- EPUB Sağlığı, gruplu bulguları ve hızlı denetime dayanan teknik puanı gösterir.
- Docker imajı Java ve EPUBCheck 5.4.0 ile EPUB uygunluk raporu üretir.
- Gelişmiş onarım tekil hedefi doğrulanan kopuk bağlantıları, dipnot dönüşlerini ve büyük/küçük harf farklılıklarını düzeltir. Önce ve sonra raporu karşılaştırılabilir.
- Büyük EPUB denetimleri için Compose örnekleri 512 MiB bellek ayırır.

## 0.13.0 — NAS testinden geçen sürüm adayı

- Künye web editörüne Open Library araması eklendi. Kaynak tek başına veya Tüm kaynaklar içinde seçilebilir.
- Open Library baskısı yüklenen kitabın ISBN'iyle uyuşmazsa toplu işlemde kontrol bekler. Alanlar tek tek seçilebilir.
- Otomatik arama Kitapyurdu ve Kitapseç'i kullanmaya devam eder. BookOrbit sağlayıcısı aynı arama ve kayıt çözümleme yollarını kullanır.
- Tek sorun kopuk bölüm bağlantılarıysa kitap toplu ZIP'e eklenebilir. Bağlantı bulguları dosya kontrolünde ve kitap listesinde görünür.
- Onarmayı dene, kitap içinde aynı kimliğe sahip tek bir nokta bulunduğunda kopuk bölüm bağlantısını çalışma kopyasında düzeltir.
- Uygula ve sıradaki, ZIP için hazırladığı kitabın ardından listedeki bir sonraki kitabı açar. Listenin sonunda Kitaplar sekmesine döner.
- Baskı aranırken arama düğmesi işlem durumunu gösterir.

## 0.12.1 — NAS-tested release candidate

- Accept EPUB and KEPUB files up to 50 MiB for editing, saved work and Kobo delivery.
- Parse one bounded upload at a time without buffering the complete multipart body.
- Keep the 17 MiB email attachment limit and existing archive safety limits.
- Includes the batch KEPUB ZIP and alternative-edition suggestions from the 0.12.0 preview.
- The NAS operator confirmed that the previously oversized EPUB now uploads.

## 0.12.0 — local preview

- Shared batch output mode: preserve per-book settings, retain original formats or produce a KEPUB ZIP. Per-book edits, covers, repaired copies and format preferences remain intact.
- Shared output preference survives optional save/resume. Invalid converted outputs are reported and excluded from the ZIP.
- Web searches can suggest another edition by title/author after an ISBN miss, with explicit mismatch labels and protected original edition fields. Public BookOrbit ISBN searches stay strict.
- 401 local tests and fixture-backed browser checks passed. Downloaded KEPUB structure, original covers and alternative-edition ISBN preservation were checked. NAS and publication are pending.

## 0.11.2 — NAS-tested release candidate

- Opt-in lexical XHTML repair with strict validation and unchanged non-chapter archive members; unknown or ambiguous content is left intact and reported.
- Reversible, per-book repaired working copies retain originals and metadata choices; work schema 3 stores both originals and working copies and reads legacy versions.
- Skip a faulty book without marking it ready or losing edits; skipped books do not repeatedly block the automatic next-book queue.
- XML diagnostics include parser positions, and a broken chapter no longer aborts optional cover discovery during metadata loading.
- Existing network/IP, Gmail mappings and BookOrbit provider contract remain unchanged.
- Includes the save/resume, empty-only batch, filters, Kindle guide, subject tags and compact comparison from the 0.11.0/0.11.1 previews.
- 390 local tests passed. The installer reported successful NAS tests including repair; the original EPUB was not independently supplied for diagnosis. GitHub CI and image publication remain pending.

## 0.11.1 — local preview

- EPUB/KEPUB subject tags with Keep/Use, per-tag add/remove, deduplication and empty-only batch protection.
- Subject elements and refinements stay intact when kept; old browser work recovers tags from original files before resuming.
- Edition selection defaults to differences; matching/empty fields are hidden and can be revealed. Editing does not lose focus when a value becomes equal.
- Save/resume moves below the workspace and remains usable above the mobile action bar.
- Existing deployment settings and BookOrbit provider contract are retained. New-work schema 2 reads version 1 records; no credentials or delivery addresses/codes are saved.

## 0.11.0 — local preview

- Explicit browser-only save/resume retains originals, edits, cover bytes, output preferences and queue filters. Credentials and delivery addresses/codes are excluded.
- Empty-only batch updates preserve existing values, intentional manual clears and selected covers; series indices must match their series.
- Turkish-aware title/author/filename search and All/Ready/Review/Error filters scope selection, search and ZIP downloads to visible books.
- Kindle onboarding displays the configured sender with a copy action and Amazon approval steps.
- Existing NAS/Azure deployment, networking, Gmail configuration and BookOrbit identity are retained. NAS acceptance and image publication remain pending.

## 0.10.0 — NAS-tested release candidate

- Full-width Books, Edit and Send tabs replace the narrow book sidebar.
- Shared selected-book context shows its title, cover, author and filename with previous/next navigation.
- Selecting a queue row opens editing; per-book edits, cover choices and formats remain attached to each book.
- Batch search and ZIP download stay in Books. Single-book search and comparison stay in Edit.
- Tabs support keyboard navigation and skip unavailable stages before upload.
- Existing backend contracts, SMTP settings and deployment networking are retained.
- 365 local tests passed; NAS acceptance was reported by the installer. CI and image publication remain pending.

## 0.9.0 — NAS-tested release candidate

- Edit/Send tabs and individual Kobo, email and Kindle destination tabs.
- Multiple EPUB/KEPUB uploads with per-book edits, cover choices and output settings.
- Sequential metadata lookup. Only a single exact ISBN match is applied automatically; other editions await review.
- Covers remain unchanged by default, including when using all metadata fields.
- Prepare-and-next workflow and a ZIP of selected ready books, with duplicate-name handling.
- A bad upload does not stop the remaining files. Progress, cancellation and bounded rate-limit retries.
- 365 local tests and fixture-backed browser checks passed. NAS acceptance reported by the installer; CI and image publication pending. The merged Dependabot action updates are retained.

## 0.8.0 — NAS-tested release candidate

- Automatic web search tries Kitapyurdu first and then Kitapseç after a failure or empty result.
- Results identify the source and exact ISBN matches. Manual editing preserves the open book and current choices.
- Removed Babil from search and lookup. BookOrbit continues to search both active providers.
- Exports keep the uploaded filename and add a single `-kunye` before the EPUB or KEPUB extension.
- Added dismissible notifications and a compact reader delivery section.
- Both READMEs open with a one-command install using the published container image.

## 0.7.0 — NAS-tested release candidate (Babil unresolved)

- Experimental Babil storefront search and restart-safe edition lookup.
- Series name/number in EPUB 2/3 and Keep/Use editing.
- Separate email-to-self and Kindle delivery with server-side target validation.
- Accessible sun and A/A buttons; compact /k screen and collapsible help.
- Numbered Turkish/English setup and standalone quick-start Compose.
- Longest-match robots rules, including query-path restrictions.

Babil did not work in the installer’s NAS test; the cause is undetermined.
Other NAS tests were reported successful. Runtime code remains identical.

## 0.6.0 — NAS-tested release candidate

- `/k` serves the Kobo receiver directly; `/receive` remains available.
- Larger, darker typography, light/dark blue themes and a persistent larger-text option.
- Optional six-digit email challenge bound to one prepared file and recipient; consumed
  before a single SMTP attempt. Code requests, retries and outgoing mail have bounded quotas.
- Existing owner-key mail delivery and provider authentication remain available.
- Content-derived asset URLs prevent reuse of older scripts after an update.
- 330 local tests passed; NAS acceptance reported by the installer. Physical Kindle,
  GitHub CI/publication and Azure update remain pending.

## 0.5.0 — unpublished preview

- Expiring Kobo browser pairing with code / QR and bounded local temporary storage.
- Optional authenticated Gmail SMTP delivery of edited standard EPUBs.
- Persistent date examples, calendar, inline validation, readable display and original timestamp details.
- Existing provider routes, identity, network templates and port retained.
- Local preview / 304 tests passed; physical readers, Gmail and NAS acceptance pending.


## 0.4.4 — Gün.ay.yıl tarih desteği / erken beta yayın adayı

- Kullan seçilen GG.AA.YYYY ve G.A.YYYY yayın tarihleri takvim denetiminden sonra
  YYYY-MM-DD biçimine çevrilir. 27.02.2025 ve 3.5.2025 desteklenir.
- Koru seçimi özgün tarihi aynen tutar; kaynak değeri sunucuda yüklenen EPUB'dan alınır.
- Geçersiz gün/ay, artık yıl hatası ve iki basamaklı yıl tahmin edilmez.
- Eski ISO tarih/saat, kapak, EPUB 3, KEPUB ve BookOrbit iş akışı korunur.
- 276 otomatik test geçti. Kullanıcı NAS testlerini başarılı bildirdi.
  GitHub CI ve imaj yayını bu paket hazırlanırken bekleniyor.

## 0.4.3 — Metadata tarih uyumluluğu / erken beta yayın adayı

- EPUB yayın tarihi saat, kesirli saniye ve saat dilimi içerdiğinde dışa aktarma
  artık reddedilmez. Koru seçilen tarihin özgün metni ve hassasiyeti korunur.
- Metadata doğrulama mesajları başlık, ISBN, tarih, dil, kişi adları veya açıklama
  gibi ilgili alanı ve düzeltme nedenini belirtir; girilen değeri mesaja dökmez.
- Hatalı takvim/saat, ISBN ve XML karakterleri için doğrulama sürer.
- Tarih alanı ISO tarih/saat için 64 karaktere çıkarıldı.
- 239 otomatik test geçti. Kullanıcı NAS testlerini başarılı bildirdi.
  GitHub CI ve imaj yayını bu paket hazırlanırken bekleniyor.

## 0.4.2 — Koru/Kullan karşılaştırması / erken beta yayın adayı

- Solda kitap ve baskı araması, sağda mevcut ve önerilen bilgiler ile kapak karşılaştırması.
- Her alan ve kapak için Koru/Kullan; Boşları doldur, Tümünü kullan ve farklı alanlar filtresi.
- Elle düzenleme, kapak yükleme ve piksel ölçüleri aynı ekranda korunur.
- Sabit alt çubuk seçilen değişiklikleri gösterir. Uygula ve indir dosyayı üretir,
  EPUB/KEPUB kontrolünü yapar ve indirir; rapor sayfada kalır.
- 1000Kitap web kaynak listesinden ve ortak aramadan çıkarıldı. Önceden
  kaydedilmiş `/book/1000kitap:<id>` kayıtları için yalnız lookup uyumluluğu sürer.
- Kitapyurdu/Kitapseç kayıtları, sağlayıcı anahtarı, API portu ve NAS ayarları korunur.
- Kullanıcı 0.4.2 NAS kurulumunu ve testlerini başarılı olarak bildirdi.
  209 otomatik test ve örnek EPUB 3/KEPUB dosyalarının EPUBCheck doğrulaması geçti.
  GitHub CI ve imaj yayını kaynak yüklemesinden sonra ayrıca kontrol edilir.

## 0.4.1 — Kitapseç / NAS test adayı

- Kitapseç web kaynak listesine ve BookOrbit'in ortak aramasına eklendi.
- Kitapseç'in Windows-1254 HTML yanıtları ve arama formu kodlaması desteklenir.
- Başlık, yazar, yayınevi, sayfa sayısı, ISBN, açıklama ve kaynak kapağı okunur.
  Kaynakta doğrulanmayan tarih, dil veya çevirmen bilgileri uydurulmaz.
- `kitapsec:<ISBN-13>` kimlikleri, boş önbellek ve yeniden başlatma sonrasında
  tam ISBN aramasıyla çözülür. Geçersiz ISBN taşıyan ürünler sonuçlara eklenmez.
- Diğer kaynaklar erişilemezken Kitapseç sonuçları `partial: true` ile döner.
  Tek kaynaklı web araması diğer kaynaklara istek göndermez.
- Kitapseç'in sabit kapak CDN'inde robots.txt 404 yanıtı yok dosya olarak
  işlenir; açık engelleme, 403, 429, 5xx veya ağ hatası aşılmaz.
- Sağlayıcı anahtarı `turkish-metadata`, eski kitap kimlikleri ve API portu korunur.
  Özel NAS paketi mevcut proje, konteyner, ağ ve IP için hazırlanır; tek etkin
  `docker-compose.yml` kullanır. Mevcut ters proxy hedefi korunur.

## 0.4.0 — Erken beta yayın adayı

- Bilgisayardan veya sürükleyerek JPG/PNG kapak seçimi; görsel yeniden sıkıştırılmaz.
- Mevcut, kaynak ve elle yüklenen kapak için gerçek piksel ölçüsü, biçim ve dosya boyutu.
- Genel web metinleri kaynaktan bağımsız; sonuçlarda gerçek kaynak adı korunur.
- Kitapyurdu, deneysel 1000Kitap ve tüm etkin kaynaklar seçenekleri web arayüzünde.
- BookOrbit aynı sağlayıcı adresinden iki kaynağı ortak süre bütçesiyle arar;
  sonuçlar dengeli sıralanır, tek kaynak hatası diğerinin sonuçlarını engellemez.
- İki kaynağın kalıcı kitap kimlikleri desteklenir; sağlayıcı anahtarı korunur.
- Tek kaynak ve birleşik aramaların önbellek anahtarları ayrıdır; kitap önbelleği
  kaynak kimlikleriyle paylaşılır ve toplam boyut sınırı korunur.
- Kapak biçimi değişince dosya uzantısı ve XHTML/SVG/CSS referansları da güncellenir.
- Kullanıcı NAS kurulumunu ve testlerini tamamladığını bildirdi. Genel kaynak
  paketi kişisel IP/ağ bilgileri ve özel NAS YAML dosyaları içermez.
- GHCR imaj yayını ve GitHub CI, v0.4.0 etiketi oluşturulduğunda ayrıca doğrulanır.

## 0.3.0 — Künye / NAS deneme adayı

- Bağımsız Künye web arayüzü; mevcut BookOrbit sağlayıcı kimliği korunur.
- İsteğe bağlı EPUB 3 yükseltmesi ve yinelenen başlangıç kapaklarının düzeltilmesi.
- İndirilecek dosyadan okunan alan ve kapak karşılaştırması; incelemeden indirme başlamaz.
- İlk yüklenen metadata, kapak ve çıktı seçeneklerine geri dönme.
- Kaynak veya hazırlanmış çıktı için sınırlı kitap kontrol raporu.
- Eksik görseller, kırık bağlantılar, içindekiler ve arşiv yapısı denetlenir.
- EPUB ve KEPUB çıktıları tarayıcı belleğinde inceleme için tutulur; dosya sunucuda saklanmaz.
- [Önizleme kapsamı ve sınırlar](docs/KUNYE_PREVIEW.md).

## 0.2.0 — Yayımlanmamış geliştirme adayı

- Mevcut .kepub/.kepub.epub metadata düzenleme; Kobo span ve bölüm dosyaları korunur.
- Gerçek EPUB → KEPUB dönüşümü: Kepubify 5.0.0, tarayıcı worker'ında ve yerel WASM dosyalarıyla.

- Aynı FastAPI servisinde EPUB yükleme, metadata düzenleme ve indirme arayüzü.
- Kitapyurdu baskı seçimi, alan bazında aktarım ve varsayılan boş alanları doldurma.
- EPUB 2/3 için yazar, çevirmen rolü, Türkçe açıklama, yayınevi, tarih, dil ve ISBN.
- İsteğe bağlı kaynak JPEG/PNG kapağı; bölüm/font dosyaları ve ana kimlik korunur.
- Sınırlı ve kalıcı saklama yapmayan ZIP/XML işleme, aynı origin ve API token kontrolü.
- 141 yerel test ve resmi API uygunluk kontrolü geçti. Tarayıcıda canlı kaynakla
  örnek EPUB yükleme, aktarma ve indirme tamamlandı. Bu ilk arayüz daha sonra kullanıcı tarafından NAS ve Kobo üzerinde denendi.
- [Ayrıntılar](docs/WEB_EDITOR.md).

## 0.1.2 — 2026-11-27 / erken beta

- `0000000000` ISBN-10 yer tutucusu ve ASCII dışı ISBN rakamları reddedilir;
  kaynaktaki yer tutucu ISBN artık ISBN-13'e dönüştürülmez.
- Geçersiz ISBN yanında başlık/yazar varsa metin aramasına devam edilir.
  Yalnız geçersiz ISBN için 400 korunur; geçerli ISBN tam eşleşme şartı değişmez.
- Önceki 502 hatası, daha sonra gelen 429 ve `Retry-After` bilgisini gizlemez.
- Sayfada gerçekten bulunan daha büyük JSON-LD kapak URL'si önceliklendirilir;
  eksik/güvenilmeyen bağlantıda doğrulanmış kaynak popup URL'sine dönülür.
- Yeniden başlatma sonrası ilk işlem olarak kalıcı kimlikle lookup dahil
  19 yeni regresyon testi eklendi. Sağlayıcı anahtarı ve kimlik biçimi korunur.
- 92 otomatik test, resmi uygunluk denetimi ve Docker kontrolleri GitHub CI'da geçti.
- amd64/arm64 hazır imajları yayımlandı; katmanları oturumsuz indirilip doğrulandı.
- Kurucu, Synology DS224+ üzerinde 0.1.2 hazır imaj denemesini tamamladığını bildirdi.
- Denetim ayrıntıları: [REVIEW-AUDIT-0.1.2.md](docs/REVIEW-AUDIT-0.1.2.md).

## 0.1.1 — 2026-11-27

- `Şehit! / Kaveh Akbar` aramasında farklı yazarlara ait kitapların dönmesi düzeltildi.
  Yazar, kaynakta başlıkla birlikte aranır; kaynak önizlemelerindeki bilinen farklı
  yazarlar ayrıntı indirilmeden elenir ve kitap ayrıntısında tekrar doğrulanır.
- Kaynak listesindeki adaylar sonuç sınırı uygulanmadan önce yazar ve normalize
  başlık benzerliğine göre sıralanır. Türkçe karakterler ve başlıktaki apostrof
  farklılıkları karşılaştırmalarda normalleştirilir.
- ISBN araması kaynakta boş dönerse başlık+yazar araması denenir. Sonuç yine de
  istenen ISBN ile tam eşleşmek zorundadır. Soğuk önbellekte yalnız ISBN ile
  aramanın kaynak indeksi sınırlaması devam eder.
- 404 dönen bir aday istenen sonuç sayısını doldurmuş sayılmaz. Ayrıntı istekleri
  kaynak başına `MAX_RESULTS` ve toplam süre bütçesiyle sınırlı kalır.
- Varsayılan süre bütçesi 12 saniyeye çıkarıldı. BookOrbit için 15 saniye veya üzeri
  timeout kullanın. Kaynak istekleri arasındaki 2 saniyelik aralık korunur.
- Synology Compose dosyasında desteklenmediği gözlenen CPU/PID kotaları kullanılmaz;
  256 MiB bellek sınırı kullanılır. Mevcut ağ adı ve sabit IP kullanıcı ayarlarıdır.
- 73 çevrimdışı test geçti. Gerçek Kitapyurdu kaynağıyla boş önbellek testi,
  `Şehit!` ISBN `9786255539007` için Kaveh Akbar / Holden Kitap kaydını 9,297 saniyede
  döndürdü; önceden doğrudan kitap lookup yapılmadı. Resmi conformance: 0 hata, 0 uyarı.
- Yayın paketi: kişisel ağ değerleri kaldırıldı; genel ve macvlan env örnekleri,
  Türkçe/İngilizce belgeler, çevrimdışı CI ve isteğe bağlı GHCR yayın iş akışı eklendi.
  0.1.1 NAS kurulumu ile sınırlı BookOrbit elle arama / Auto-fill denemesi doğrulandı.

## 0.1.0

İlk FastAPI sağlayıcısı, Kitapyurdu HTML adaptörü, Docker paketleri ve resmi
BookOrbit sözleşmesi testleri.
