import 'package:material_ui/material_ui.dart';
import 'package:webview_flutter/webview_flutter.dart';

class ComputerControl extends StatefulWidget {
  const ComputerControl({super.key, required this.address, required this.name});

  final Uri address;
  final String name;

  @override
  State<ComputerControl> createState() => _ComputerControlState();
}

class _ComputerControlState extends State<ComputerControl> {
  late final WebViewController controller;
  bool loading = true;
  bool failed = false;

  @override
  void initState() {
    super.initState();
    controller = WebViewController();
    configure();
  }

  Future<void> configure() async {
    try {
      await controller.setJavaScriptMode(JavaScriptMode.unrestricted);
      await controller.setBackgroundColor(const Color(0xfffaf9fe));
      await controller.setOnJavaScriptConfirmDialog((request) async {
        if (!mounted) return false;
        return await showDialog<bool>(
              context: context,
              builder: (ctx) => AlertDialog(
                title: const Text('İşlemi onayla'),
                content: Text(request.message),
                actions: [
                  TextButton(
                    onPressed: () => Navigator.pop(ctx, false),
                    child: const Text('Vazgeç'),
                  ),
                  FilledButton(
                    onPressed: () => Navigator.pop(ctx, true),
                    child: const Text('Onayla'),
                  ),
                ],
              ),
            ) ??
            false;
      });
      await controller.setNavigationDelegate(
        NavigationDelegate(
          onNavigationRequest: (request) {
            final uri = Uri.tryParse(request.url);
            if (uri?.scheme == 'zremote' && uri?.host == 'computers') {
              if (mounted) Navigator.pop(context);
              return NavigationDecision.prevent;
            }
            if (uri == null ||
                uri.scheme != widget.address.scheme ||
                uri.host != widget.address.host ||
                uri.port != widget.address.port ||
                uri.userInfo.isNotEmpty) {
              return NavigationDecision.prevent;
            }
            return NavigationDecision.navigate;
          },
          onPageFinished: (_) {
            if (mounted) setState(() => loading = false);
          },
          onWebResourceError: (error) {
            if (error.isForMainFrame == true && mounted) {
              setState(() => failed = true);
            }
          },
          onHttpError: (error) {
            if (error.request?.uri.path == '/' && mounted) {
              setState(() => failed = true);
            }
          },
        ),
      );
      await controller.loadRequest(widget.address);
    } catch (_) {
      if (mounted) setState(() => failed = true);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: failed
          ? Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.wifi_off_rounded, size: 44),
                    const SizedBox(height: 14),
                    Text(
                      '${widget.name} ile bağlantı kurulamadı.',
                      textAlign: TextAlign.center,
                    ),
                    const Text(
                      'Windows sunucusunu ve Wi-Fi bağlantını kontrol et.',
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 16),
                    FilledButton(
                      onPressed: () {
                        setState(() {
                          failed = false;
                          loading = true;
                        });
                        configure();
                      },
                      child: const Text('Tekrar dene'),
                    ),
                    TextButton(
                      onPressed: () => Navigator.pop(context),
                      child: const Text('Bilgisayarlara dön'),
                    ),
                  ],
                ),
              ),
            )
          : Stack(
              children: [
                WebViewWidget(controller: controller),
                if (loading)
                  ColoredBox(
                    color: const Color(0xfffaf9fe),
                    child: Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const CircularProgressIndicator(),
                          const SizedBox(height: 12),
                          Text('${widget.name} açılıyor…'),
                          TextButton(
                            onPressed: () => Navigator.pop(context),
                            child: const Text('Vazgeç'),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
    ),
  );
}
