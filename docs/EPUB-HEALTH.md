# EPUB Sağlığı

**Düzenle** sekmesinde **EPUB Sağlığı** altında hızlı denetimi, teknik puanı ve onarım bulgularını görebilirsin. Teknik puan, tamamlanan hızlı denetimde 100'den başlar. Hata başına 10, uyarı başına 3 puan düşer. Alt sınır sıfırdır. Kısmi denetimde hangi bulguların görüldüğü raporlanır ve puan beklemede kalır.

**Onarmayı dene** çalışma kopyasında doğrulanabilen XHTML ve bağlantı kusurlarını düzeltir. Bağlantının hedef dosyasında veya kimliğinde yalnız büyük ya da küçük harf farkı varsa ve hedef tekilse bağlantı güncellenir. Onarım öncesi ve sonrası hata, uyarı ve puan panelde karşılaştırılır. **Onarımı geri al** özgün dosyaya döner.

Dipnotun eski kimliği bulunamıyorsa Künye hedef bölümdeki dönüş bağlantılarını inceler. Dönüş bağlantısı ilk bağlantının kimliğine gidiyorsa ve iki uç da tekil olarak doğrulanabiliyorsa kopuk bağlantıyı düzeltir. Aynı kimlik başka bölümlerde de geçse bile, aynı bölümdeki dönüş bağlantısı tekil hedefi doğrulayabilir. Belirsiz kalan bağlantılar sağlık raporunda görünür.

## EPUBCheck’i çalıştır

0.14.0 Docker imajı Java ve EPUBCheck 5.4.0 içerir. Künye doğrulayıcıyı imajdaki
yolundan çalıştırır. Büyük kitaplar için Compose örnekleri 512 MiB konteyner
belleği ayırır. Her denetim geçici dosyalar kullanır. Denetim süresi 45 saniye,
Java öbek belleği 112 MiB ile sınırlandırılır.

Docker dışında kullanıyorsan Java ile resmî EPUBCheck dağıtımını kur. JAR ve
bağımlılık klasörlerini birlikte sakla ve `EPUBCHECK_JAR` değişkenini bu JAR'ın
tam yoluna ayarla. `EPUBCHECK_JAVA` değişkeni isteğe bağlıdır ve varsayılanı
`java`dır. [EPUBCheck kurulum belgeleri](https://www.w3.org/publishing/epubcheck/docs/installation/).

Çalışma kopyasını veya hazırlanmış çıktıyı EPUBCheck ile denetleyebilirsin. Resmî uygunluk sonucu ve EPUBCheck sürümü teknik puanın yanında görünür.
