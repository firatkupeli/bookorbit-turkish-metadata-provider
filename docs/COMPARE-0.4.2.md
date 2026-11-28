# Künye 0.4.2 — Koru/Kullan karşılaştırması

Bu sürüm erken beta yayın adayıdır. Kullanıcı 0.4.2 NAS güncellemesini ve
testlerini başarılı olarak bildirdi. Bu, sınırlı kullanıcı kabul testidir;
cihaz ve biçim adımları bağımsız olarak tek tek doğrulanmadı. GitHub Tests,
etiket ve GHCR yayını sonraki aşamadır; NAS sonucu bunların yerine geçmez.

## Akış

1. EPUB/KEPUB'u soldan yükleyin. Sol panelde Kitapyurdu veya Kitapseç üzerinden
   doğru baskıyı arayın; Tüm kaynaklar iki kaynağı aynı süre bütçesiyle arar.
2. Bir baskı seçince sağ tarafta mevcut ve önerilen bilgi yan yana görünür.
   Başlangıçta Koru seçilidir. Kullan sağdaki değeri çıktı için seçer; Koru
   yüklenen dosyanın ilgili alanına döner. Sağdaki metinler elle düzenlenebilir.
3. Boşları doldur yalnız orijinal dosyadaki boş alanları seçer. Tümünü kullan
   sağdaki kullanılabilir alanları ve hazır kaynak kapağını seçer. Her seçim
   daha sonra tek tek değiştirilebilir. Kaynakta olmayan alanlar boşaltılmaz.
4. Kapak satırında gerçek ölçü/biçim/boyut bilgisi görünür. Kaynak kapağı veya
   yüklenen JPG/PNG seçilebilir. Yüklenen kapak Kullan olarak seçilir; Koru
   orijinal kapağı çıktı için tutar. Kapak dosyası değiştirilmeden kullanılır.
5. Alt çubuk değişecek alanları, kapağı ve biçimi sayar. Uygula ve indir
   dosyayı üretir, aynı dosyayı kontrol eder ve indirir. Ayrı karşılaştırma
   penceresi açılmaz. Kontrol raporu sayfada görünür; orijinal dosya korunur.

EPUB 3 isteğe bağlıdır. KEPUB tarayıcıdaki resmi Kepubify WebAssembly ile
hazırlanır; mevcut KEPUB yeniden dönüştürülmez. Dosya kontrolü bir görünüm
veya fiziksel cihaz uyumluluğu garantisi değildir.

Baskı veya kaynak değişince önceki kaynağın otomatik alan seçimleri sıfırlanır;
elle düzenlenen alanlar ve yüklenen kapak korunur. İlk bilgilere dön tüm
değişiklikleri, kapak ve biçim seçimlerini orijinal dosyaya döndürür.

## Kaynaklar ve BookOrbit

Yeni `/search` istekleri yalnız Kitapyurdu ve Kitapseç'i arar. Webde 1000Kitap
seçimi ve yeni 1000Kitap kapağı kullanımı kabul edilmez. Daha önce kaydedilen
`/book/1000kitap:<id>` kimliklerinin sorgulanması hala eski kaynağa istek
gönderebilir; bu geriye uyum içindir, yeni aramaları etkilemez. Önceden
kaydedilmiş kitabın metadata bilgisi Künye tarafından topluca değiştirilmez.

`turkish-metadata` sağlayıcı anahtarı, `/provider/info`, `/search`, `/book/...`
ve port 8080 korunur. Özel NAS paketi mevcut ağ, sabit IP, token ve ters proxy
hedefini koruyacak biçimde hazırlandı. Bu özel yapılandırma genel kaynak
paketinde bulunmaz. NAS'a ait gerçek ayarları veya özel ZIP'i yayımlamayın.

## Doğrulama

- 209 otomatik test; kaynağın yeni aramalardan çıkması, eski kayıt erişimi,
  API sözleşmesi, EPUB/kapak/EPUB 3/KEPUB kontrolleri dahil.
- Tarayıcıda Koru/Kullan, elle düzenleme, boş alanları doldurma, toplu seçim,
  farklı alanlar filtresi, kaynak değişimi ve manuel kapak doğrulandı.
- İndirilen EPUB dosyası ayrıca açılarak Koru alanlarının ve orijinal kapağın
  kaldığı; Kullan alanlarının seçilen değerleri aldığı doğrulanır.
- Kaynak kapaklı EPUB 3 ve manuel kapaklı KEPUB dosyaları EPUBCheck 5.4.0 ile
  doğrulandı: iki dosyada da 0 hata ve 0 uyarı.
- Resmi Go uygunluk aracı mevcut Windows uygulama denetimi nedeniyle burada
  çalıştırılamadı. Ubuntu CI iş akışı korunur; bu sürümün GitHub sonucu henüz
  doğrulanmadı. Fiziksel Kobo veya ARM64 testi bağımsız olarak doğrulanmadı.
  [Makinece okunabilir kayıt](preview-verification-0.4.2.json).
