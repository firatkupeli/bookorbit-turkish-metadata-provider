# Künye 0.12.0 — toplu KEPUB ve alternatif baskılar

Bu sürüm ayrı yerel önizlemedir. Yeni ortam değişkeni gerekmez. Mevcut NAS/Azure ağı, IP, Gmail ve BookOrbit sağlayıcı kimliği değiştirilmez.

## Toplu indirme biçimi

Kitaplar sekmesinde hazır kitaplarını seç. **Toplu indirme biçimi** alanında:

- **Kitapların kendi ayarlarını kullan:** her kitabın Düzenle sekmesindeki tercihi uygulanır; varsayılandır.
- **Orijinal biçimleri koru:** yüklenen EPUB veya mevcut KEPUB biçimini korur. KEPUB'u standart EPUB'a geri dönüştürmez.
- **Kobo KEPUB (.kepub.epub):** seçili hazır kitapları sırayla KEPUB hazırlayıp tek ZIP indirir. Mevcut KEPUB gereksiz yere tekrar dönüştürülmez.

**Hazır olanları KEPUB ZIP indir (N)** ile her kitaba ayrı ayrı girmen gerekmez. İşlem yalnız filtrelerde görünen, seçili ve Hazır kitapları kapsar. Kontrol bekleyen veya Hatalı kitaplar otomatik hazır sayılmaz. Yeni kaynak araması yapılmaz; her kitabın mevcut metaveri, kapak, onarım ve EPUB 3 tercihleri kullanılır.

Toplu biçim, tekli kitabın kayıtlı indirme tercihini değiştirmez. Ortak tercih isteğe bağlı Çalışmayı kaydet/devam et kaydına dahil edilir; eski kayıtlarda varsayılan kitap ayarlarıdır. Dönüşen çıktılar yeniden kontrol edilir; hata veren dosya ZIP'e eklenmez ve kitapta gösterilir. Diğerleri tamamlanabilir. İlerleme ve İşlemi durdur kullanılabilir; durdurulmuş işlem kendiliğinden ZIP indirmez.

## ISBN bulunamazsa başka baskı ara

ISBN ile aramada sonuç çıkmaz ve hem kitap adı hem yazar girilmişse aynı kaynak seçimiyle başlık/yazar araması yapılır. Kaynakların hata ve süre sınırları korunur; erişimi reddeden kaynağa aynı istekte farklı arama bahanesiyle tekrar gidilmez. İlk aramada tam ISBN bulunursa ek arama yapılmaz.

Olası alternatifler, başlık benzerliği ve yazar bilgisiyle ayıklanır. **ISBN farklı · Olası başka baskı** işareti ve kaynak ISBN'i sonuçta görünür. Bu bir baskı doğrulaması değildir; dil, çevirmen, yayınevi ve tarihi inceleyerek uygun sonucu seç.

Arama kutusundaki ve kitabındaki özgün ISBN silinmez. Bir alternatif seçince kapak varsayılan olarak korunur. **Tümünü kullan / Boşları doldur**, alternatif baskıda ISBN, yayınevi, yayın tarihi, çevirmen, dil ve seri bilgilerini kendiliğinden seçmez. Bu alanı gerçekten değiştirmek istiyorsan kendi satırındaki **Kullan** düğmesini seç. Açıklama gibi diğer alanları alırken özgün baskı bilgilerini koruyabilirsin.

Toplu kaynak aramasında farklı ISBN'li aday **Kontrol bekleyen** kalır; otomatik uygulanmaz. Tekli ve toplu web araması aynı alternatif akışını kullanır. BookOrbit'in mevcut `/search` ISBN sözleşmesi tam eşleşmeyi korur; kaynak ID'leri ve `/book/{id}` yolları değişmez.

## Önizleme örnekleri

Yerel fixture ekranı gerçek kaynaklara veya SMTP'ye bağlanmaz.

1. **4 deneme kitabını yükle → Seçilenlerin bilgilerini bul** ile iki hazır, iki kontrol/elle düzenleme örneği oluşur.
2. **Toplu indirme biçimi → Kobo KEPUB** seçip ZIP indir. ZIP'te yalnız iki hazır kitap bulunmalı; tekli çıktı tercihleri korunmalı.
3. **Farklı ISBN / baskı örneği** ekle; Düzenle'de Baskıları ara. Kaynakta başka ISBN'li örnek bulunur.
4. Sonucu seçip Tümünü kullan: açıklama seçilir, ISBN ve kapak korunur. Çıktıyı indirip kontrol edebilirsin.
5. İstersen çalışmayı kaydet, yenile ve Devam et. Toplu biçim ve alternatif baskının koruma davranışı geri gelmeli.

## Kaynak araştırması

Bu önizlemeye yeni sağlayıcı eklenmedi. Goodreads'in genel robot kuralları `/search` yolunu kapatıyor; Amazon Creators API hesap ve erişim önkoşulları istiyor. Kullanıcı Amazon API hesabı olmadığını belirterek bu sürümde toplu KEPUB ve baskı eşleştirmesiyle devam edilmesini seçti.

Birincil kaynaklar, 4 Aralık 2026:
[Goodreads robots.txt](https://www.goodreads.com/robots.txt),
[Amazon Creators API önkoşulları](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/introduction).
