import 'package:material_ui/material_ui.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import 'computer.dart';

class PairScanner extends StatefulWidget {
  const PairScanner({super.key});

  @override
  State<PairScanner> createState() => _PairScannerState();
}

class _PairScannerState extends State<PairScanner> {
  bool finished = false;
  String hint = 'Windows panelindeki Telefon Bağla kodunu kameraya gösterin.';

  void read(BarcodeCapture capture) {
    if (finished) return;
    for (final code in capture.barcodes) {
      if (code.format != BarcodeFormat.qrCode || code.rawValue == null) {
        continue;
      }
      try {
        final target = ComputerAddress.parse(code.rawValue!);
        if (target.pin != null) {
          finished = true;
          Navigator.pop(context, target);
          return;
        }
      } on FormatException {
        // Başka türdeki QR kodları eşleştirme adresi olarak kullanılamaz.
      }
      setState(() => hint = 'Geçerli bir Z-Remote eşleştirme kodu okutun.');
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('QR ile eşleştir')),
    body: SafeArea(
      child: Column(
        children: [
          Expanded(
            child: MobileScanner(
              onDetect: read,
              errorBuilder: (context, _) => const Center(
                child: Padding(
                  padding: EdgeInsets.all(24),
                  child: Text(
                    'Kameraya erişilemedi. Cihaz ayarlarından kamera iznini açabilir veya bilgisayar adresini elle girebilirsiniz.',
                  ),
                ),
              ),
            ),
          ),
          Padding(padding: const EdgeInsets.all(20), child: Text(hint)),
        ],
      ),
    ),
  );
}
