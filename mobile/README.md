# Z-Remote mobil

Android ve iOS uygulaması aynı Flutter arayüzünü kullanır. Kayıtlı bilgisayarlar telefonda saklanır. Bağlantı durumu her bilgisayarın yerel sunucusundan okunur. Kontrol ekranını seçilen Windows sunucusu sağlar, böylece tarayıcı ve mobil uygulama aynı kumandaları ve hareketleri kullanır.

Windows uygulamasını başlatın. Telefonda **Ekle** ile QR kodu okutun veya yerel adresi girin. Kayıtlı bilgisayara dokunarak kontrol ekranını açabilirsiniz. VLC ve OBS kısayolları bilgisayardaki etkin pencereye gönderilir.

## Geliştirme

Flutter 3.50.1 ile bu klasörde çalıştırın. Android derlemesi için Android SDK ve JDK 21 kullanın. `flutter doctor -v` çıktısında Flutter'ın kullandığı Java sürümünü doğrulayın.

```sh
flutter pub get
flutter analyze
flutter test
flutter run
```

## Paketleme

Android test paketi için `flutter build apk --debug` kullanın. Dağıtım imzası için `android/key.properties` dosyasında kendi `storeFile`, `storePassword`, `keyAlias` ve `keyPassword` değerlerinizi tanımlayıp `flutter build appbundle --release` komutunu çalıştırın. Anahtar deposu yolu Android proje köküne göre çözülür.

iOS için macOS üzerinde Xcode ile `ios/Runner.xcworkspace` dosyasını açın. Runner hedefinde imzalama takımını ve uygulama kimliğini ayarlayın. `flutter build ipa --release` ile dağıtım paketini oluşturabilirsiniz.
