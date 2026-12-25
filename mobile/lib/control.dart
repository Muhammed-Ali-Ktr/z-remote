import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';

import 'package:record/record.dart';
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
  final recorder = AudioRecorder();
  StreamSubscription<List<int>>? audio;
  int generation = 0;
  bool starting = false;
  late final AppLifecycleListener lifecycle;

  static const mic = MethodChannel('app.zremote/mic');
  Timer? refresh;
  String? warning;

  // The 1.1 desktop page streams through WebView. On Android the service owns
  // its own socket, so WebView suspension and control reconnects are harmless.
  Future<void> bindAndroidMic() async {
    if (!mounted) return;
    await controller.runJavaScript(r"""
      (() => {
        const button = document.getElementById('micToggle');
        if (!button || window.renderZMic) return;
        const label = document.getElementById('micStatus');
        const nav = document.getElementById('modeNav');
        const hint = document.querySelector('#tab-mic p:last-child');
        if (hint) hint.textContent = 'Ses yerel ağda şifrelenmeden iletilir. Yalnızca güvenilir ağlarda kullanın. Arka planda yayını bildirimden durdurabilirsiniz.';
        button.onclick = () => ZMic.postMessage('toggle');
        document.getElementById('disconnect')?.addEventListener('click', () => ZMic.postMessage('stop'));
        window.renderZMic = (active, text) => {
          label.textContent = text;
          button.classList.toggle('active', active);
          nav.classList.toggle('recording', active);
          if (active) button.disabled = false;
        };
      })()
    """);
    refresh?.cancel();
    await showMicState();
    if (mounted) {
      refresh = Timer.periodic(
        const Duration(seconds: 1),
        (_) => showMicState(),
      );
    }
  }

  Future<void> showMicState() async {
    if (!mounted ||
        WidgetsBinding.instance.lifecycleState != AppLifecycleState.resumed) {
      return;
    }
    final state = await mic.invokeMapMethod<String, dynamic>('status');
    if (!mounted || state == null) return;
    final active = state['active'] == true;
    final text = active ? state['text'] : warning ?? state['text'];
    try {
      await controller.runJavaScript(
        'window.renderZMic?.($active, ${jsonEncode(text)})',
      );
    } on PlatformException {
      // The control page may be navigating.
    }
  }

  Future<void> androidAction(String action) async {
    if (action != 'toggle' && action != 'stop') return;
    warning = null;
    final state = await mic.invokeMapMethod<String, dynamic>('status');
    if (action == 'stop' || state?['active'] == true) {
      generation++;
      await mic.invokeMethod('stop');
    } else {
      await startAudio();
    }
    await showMicState();
  }

  Future<void> shareInBackground(int id) async {
    if (await mic.invokeMethod<bool>('notifications') != true) {
      warning = 'Yayın için bildirimleri etkinleştirin.';
      return;
    }
    if (!mounted || generation != id) return;
    final token = await controller.runJavaScriptReturningResult(
      "JSON.stringify(localStorage.getItem('zremote_token') || '')",
    );
    dynamic value = token;
    for (int i = 0; i < 2 && value is String && value.startsWith('"'); i++) {
      value = jsonDecode(value);
    }
    if (!mounted || generation != id) return;
    if (value is! String ||
        value.isEmpty ||
        await mic.invokeMethod<bool>('start', {
              'origin': widget.address.origin,
              'token': value,
            }) !=
            true) {
      warning = 'Kumandayı açıp yeniden deneyin.';
    }
  }

  Future<void> stopAudio() async {
    generation++;
    final old = audio;
    audio = null;
    await old?.cancel();
    if (old != null) await recorder.stop();
  }

  Future<void> startAudio() async {
    if (starting || audio != null || !mounted) return;
    starting = true;
    final id = ++generation;
    try {
      final consent = await showDialog<bool>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: const Text('Mikrofonu paylaş'),
          content: Text(
            Platform.isAndroid
                ? 'Sesiniz ${widget.address.host} adresine şifrelenmeden iletilecek. Ekran kilitlendiğinde ve uygulamayı son uygulamalardan kaldırdığınızda yayın sürer. Bildirimden Durdur seçeneğini kullanabilirsiniz.'
                : 'Sesiniz ${widget.address.host} adresine iletilecek. Yalnızca güvendiğiniz ağda devam edin.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: const Text('Vazgeç'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(ctx, true),
              child: const Text('Paylaş'),
            ),
          ],
        ),
      );
      if (consent != true ||
          id != generation ||
          !await recorder.hasPermission()) {
        throw StateError('İzin verilmedi');
      }
      if (id != generation || !mounted) return;
      if (Platform.isAndroid) {
        await shareInBackground(id);
        return;
      }
      final stream = await recorder.startStream(
        const RecordConfig(
          encoder: AudioEncoder.pcm16bits,
          sampleRate: 48000,
          numChannels: 1,
        ),
      );
      if (id != generation || !mounted) {
        await recorder.stop();
        return;
      }
      audio = stream.listen(
        (data) async {
          for (int i = 0; i < data.length && generation == id; i += 9600) {
            final part = data.sublist(
              i,
              i + 9600 < data.length ? i + 9600 : data.length,
            );
            try {
              await controller.runJavaScript(
                "window.micData?.('${base64Encode(part)}')",
              );
            } catch (_) {
              await stopAudio();
            }
          }
        },
        onError: (_) => endAudio(),
        onDone: () {
          if (generation == id) endAudio();
        },
      );
    } catch (_) {
      if (Platform.isAndroid) {
        warning = 'Paylaşım başlatılmadı. Mikrofon ve bildirim izinlerini kontrol edin.';
      } else if (id == generation) {
        await endAudio();
      }
    } finally {
      starting = false;
    }
  }

  Future<void> endAudio() async {
    await stopAudio();
    if (mounted) await controller.runJavaScript('window.micData?.(null)');
  }

  @override
  void dispose() {
    refresh?.cancel();
    lifecycle.dispose();
    stopAudio().whenComplete(recorder.dispose);
    super.dispose();
  }

  bool loading = true;
  bool failed = false;

  @override
  void initState() {
    super.initState();
    controller = WebViewController();
    lifecycle = AppLifecycleListener(
      onPause: Platform.isAndroid ? null : endAudio,
      onResume: Platform.isAndroid ? showMicState : null,
    );
    controller
        .addJavaScriptChannel(
          'ZMic',
          onMessageReceived: (message) {
            if (Platform.isAndroid) {
              androidAction(message.message);
              return;
            }
            if (message.message == 'start') startAudio();
            if (message.message == 'stop') stopAudio();
          },
        )
        .then((_) => configure());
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
          onPageStarted: (_) => stopAudio(),
          onPageFinished: (_) {
            if (Platform.isAndroid) bindAndroidMic();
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
