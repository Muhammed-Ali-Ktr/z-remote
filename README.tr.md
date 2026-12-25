# Z-Remote

<img src="web/icon-192.png" alt="Z-Remote logosu" width="96" height="96">

Telefonunu aynı yerel ağdaki bir Windows bilgisayarın kumandasına dönüştür. [English](README.md)

Sürüm 1.1.0 · [Yeni özellikler ve Z Mic kurulumu](docs/publication/v1.1.0.md)

Muhammet Ali Kıtır tarafından [Zift Studio](https://ziftstudio.site/) çatısı altında geliştirildi. [Geliştirici portföyü](https://muhammetalikitir.com/)

## Özellikler

- QR kod veya PIN ile eşleştirme, bağlı cihazları görüntüleme, erişim kaldırma ve uzaktan kontrolü duraklatma.
- Dokunmatik yüzeyle imleç hareketi, tıklama, sürükleme ve kaydırma. Klavye ile metin ve kısayol gönderme.
- Medya, sunum, Windows ses düzeyi, VLC ve OBS kumandaları. JSON ile özel kumandalar.

## Kurulum ve bağlantı

[GitHub Releases](https://github.com/Muhammed-Ali-Ktr/z-remote/releases) sayfasından kurulum dosyasını veya taşınabilir ZIP’i indir. Dosyayı `SHA256SUMS.txt` ile doğrula. Kurulumdan sonra Başlat menüsünden Z-Remote’u aç. Taşınabilir sürüm için ZIP’i açıp `z-remote.exe` dosyasını çalıştır.

Telefonu ve bilgisayarı aynı güvenilir yerel ağa bağla. Windows uygulamasında **Genel Bakış** bölümündeki QR kodu telefon kamerasıyla okut. Mobil uygulamada **Ekle** üzerinden QR kodu veya yerel adres ve PIN’i kullanabilirsin. Bağlantı şifrelenmez. Sunucu yeniden başlarsa güncel PIN ile yeniden eşleştir.

Derleme komutları [İngilizce README’de](README.md#build-and-run), Android ve iOS adımları [mobil derleme kılavuzunda](mobile/README.md) yer alır. Katkı ve güvenlik bildirimi için [katkı kılavuzuna](CONTRIBUTING.md) ve [güvenlik politikasına](SECURITY.md) bak. Projenin lisansı [Apache 2.0](LICENSE). Telif bilgisi [NOTICE](NOTICE) dosyasında yer alır. Üçüncü taraf bağımlılıkların kendi lisansları geçerlidir.
