# Z-Remote

<img src="web/icon-192.png" alt="Z-Remote logosu" width="96" height="96">

Telefonunu aynı yerel ağdaki bir Windows bilgisayarın kumandasına dönüştür. [English](README.md)

**Android 7.0+** · [İmzalı APK’yı indir](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/Z-Remote-1.2.0-Android.apk) · [SHA-256](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/Z-Remote-1.2.0-Android.apk.sha256)

**v1.2.0 · Windows x64** &nbsp; [Kurulumu indir](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/Z-Remote-1.2.0-Windows-x64-Setup.exe) · [Taşınabilir ZIP](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/Z-Remote-1.2.0-Windows-x64-Portable.zip) · [SHA-256](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/SHA256SUMS.txt)

**Hemen dene** · Windows’ta Z-Remote’u aç ve telefonunun kamerasıyla QR kodu okut. Fare, klavye ve medya kumandaları tarayıcıda çalışır. Hesap gerekmez. **Z Mic** için ayrıca mobil uygulama ve VB-CABLE gerekir.

Fare | Klavye | Medya | Mikrofon
:---: | :---: | :---: | :---:
![Fare](docs/screenshots/touchpad.png) | ![Klavye](docs/screenshots/keyboard.png) | ![Medya](docs/screenshots/media.png) | ![Mikrofon](docs/screenshots/mic.png)

## 1.2.0 ile neler yapabilirsin?

- **Pencereleri taşı.** İmleci pencerenin başlık çubuğuna getir. Genişletilmiş fare yüzeyine basılı tutup kaydır veya **Sol** düğmesini basılı tutarken diğer parmağını yüzeyde gezdir. Çift dokunarak pencereyi büyüt ya da eski boyutuna döndür. İki parmakla sayfayı kaydır.
- **Yazma biçimini seç.** **Ayarlar → Klavye modu** menüsünde veya Klavye ekranında **Anında yaz** ile yazdıklarını etkin pencereye aktar. Mesajı önce telefonda düzenlemek için **Önce yaz, sonra gönder** seçeneğini kullan. Anlık modda bilgisayardaki imleci metnin sonunda tut. Başka bir alana geçmeden önce telefondaki metni temizle.
- **Fotoğrafları ve slaytları ilerlet.** Medya ekranındaki **Fotoğraf**, **Ses** ve **Video** düğmeleri Windows’un Resimler, Müzik ve Videolar klasörlerini açar. Görüntüleyici veya sunum penceresi etkinken ilgili satırdaki okları kullan.
- **Telefonunu mikrofon olarak kullan.** Z Mic açıkken fare ve klavye sekmelerine geçebilirsin. Android’de paylaşımı uygulama açıkken başlat ve bildirimlere izin ver. Ekranı kilitlesen veya uygulamayı son uygulamalardan kaldırsan bile yayın sürer. Bildirimdeki **Durdur** düğmesiyle veya mikrofon simgesiyle yayını bitir. iOS’ta uygulama ön planda kalmalıdır.

Oynatmayı ve Windows ses düzeyini yönetebilir, VLC ve OBS kısayollarını kullanabilirsin. Windows’ta **Kumandalar** bölümünden kendi JSON kumandalarını ekleyebilirsin.

## Kurulum ve eşleştirme

1. Yukarıdaki Windows paketlerinden birini indir. Dosyanın SHA-256 değerini doğrula. Kurulum dosyasını çalıştırıp Başlat menüsünden **Z-Remote**’u aç veya ZIP’i çıkarıp `z-remote.exe` dosyasını çalıştır.
2. Telefonu ve bilgisayarı aynı güvenilir yerel ağa bağla. Bilgisayar Ethernet, telefon Wi-Fi kullanabilir. Normal kullanımda internet gerekmez.
3. Windows’ta **Genel Bakış** ekranını aç. Telefon kamerasıyla QR kodu okut veya mobil uygulamada **Ekle**’ye dokun. Yerel adresi ve beş dakika geçerli PIN’i elle de girebilirsin.
4. Windows’tan bağlı cihazları görebilir, erişimi iptal edebilir veya kontrolü duraklatabilirsin. Sunucu yeniden başladığında güncel PIN ile tekrar eşleştir.

## Z Mic kurulumu (deneysel)

Android için yukarıdaki imzalı APK’yı kur. iOS için [mobil uygulamayı kaynak koddan derle](mobile/README.md). Tarayıcıdan ses aktarımı desteklenmez.

Telefonunda test APK’sı kuruluysa imza farklı olduğu için önce onu kaldır. Kaldırma işlemi kayıtlı bilgisayarları siler. Kurulumdan sonra QR kodla yeniden eşleştir.

1. Windows’a [VB-CABLE](https://vb-audio.com/Cable/) sürücüsünü kur ve bilgisayarı yeniden başlat.
2. Z-Remote mobil uygulamasından eşleş, **Mikrofon** sekmesine gir, mikrofon simgesine dokun ve paylaşım izni ver.
3. Görüşme veya kayıt uygulamasında mikrofon olarak **CABLE Output** seç. Z-Remote sesi **CABLE Input** üzerinden gönderir. Paylaşımı bitirmek için mikrofon simgesine tekrar dokun.

**Gizlilik** · Kontrol komutları ve ses yerel ağda şifrelenmeden iletilir. Yalnızca güvenilir özel ağları kullan. TCP 9002 bağlantı noktasını internete açma. Eşleştirme ekranını paylaşırken QR kodu ve PIN’i gizle.

## Geliştirme ve katkı

Derleme komutları [İngilizce README’de](README.md#build-and-run), Android ve iOS adımları [mobil derleme kılavuzunda](mobile/README.md) yer alır. Katkı ve güvenlik bildirimi için [katkı kılavuzuna](CONTRIBUTING.md) ve [güvenlik politikasına](SECURITY.md) bak. Projenin lisansı [Apache 2.0](LICENSE). Telif bilgisi [NOTICE](NOTICE) dosyasında yer alır. Üçüncü taraf bağımlılıkların kendi lisansları geçerlidir.

Muhammet Ali Kıtır tarafından [Zift Studio](https://ziftstudio.site/) çatısı altında geliştirildi. [Geliştirici portföyü](https://muhammetalikitir.com/)
