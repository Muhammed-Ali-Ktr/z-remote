import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'computer.dart';
import 'control.dart';
import 'scanner.dart';

void main() => runApp(const RemoteApp());

const brand = Color(0xff6234d1);
const surface = Color(0xfffaf9fd);
const border = Color(0xffdedbe9);
const remotes = [
  ('Medya', Icons.play_circle_outline, 'medya'),
  ('Mikrofon', Icons.mic_none_rounded, 'mikrofon'),
  ('Sunum', Icons.slideshow_outlined, 'sunum'),
  ('Sistem', Icons.power_settings_new, 'sistem'),
  ('VLC', Icons.traffic_outlined, 'vlc'),
  ('OBS', Icons.videocam_outlined, 'obs'),
  ('Özel', Icons.grid_view_outlined, 'ozel'),
];

class RemoteApp extends StatelessWidget {
  const RemoteApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Z-Remote',
    debugShowCheckedModeBanner: false,
    locale: const Locale('tr'),
    supportedLocales: const [Locale('tr')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: brand),
      scaffoldBackgroundColor: surface,
      useMaterial3: true,
    ),
    home: const ComputerHome(),
  );
}

class ComputerHome extends StatefulWidget {
  const ComputerHome({super.key});
  @override
  State<ComputerHome> createState() => _ComputerHomeState();
}

class _ComputerHomeState extends State<ComputerHome>
    with WidgetsBindingObserver {
  final pcs = <Computer>[];
  final online = <Uri, bool>{};
  late final Future<SharedPreferences> preferences;
  Timer? timer;
  int page = 0;
  bool loading = true;
  bool refreshing = false;
  bool manage = false;
  bool viewing = false;
  Uri? lastUsed;
  String? notice;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    preferences = SharedPreferences.getInstance();
    restore();
    timer = Timer.periodic(const Duration(seconds: 8), (_) => refresh());
  }

  @override
  void dispose() {
    timer?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) refresh();
  }

  Future<void> restore() async {
    try {
      final store = await preferences;
      final entries = store.getStringList('computers') ?? [];
      for (final entry in entries) {
        try {
          final pc = Computer.fromJson(jsonDecode(entry));
          if (pc != null && pcs.every((other) => other.origin != pc.origin)) {
            pcs.add(pc);
          }
        } on FormatException {
          continue;
        }
      }
      lastUsed = Uri.tryParse(store.getString('lastUsed') ?? '');
    } catch (_) {
      notice = 'Kayıtlı bilgisayarlar okunamadı.';
    }
    if (!mounted) return;
    setState(() => loading = false);
    await refresh();
  }

  Future<void> save() async {
    final store = await preferences;
    await store.setStringList(
      'computers',
      pcs.map((pc) => jsonEncode(pc.toJson())).toList(),
    );
    if (lastUsed != null) {
      await store.setString('lastUsed', lastUsed.toString());
    }
  }

  bool permissionDenied = false;
  Future<bool> access({bool retry = false}) async {
    if (!Platform.isAndroid) return true;
    if (permissionDenied && !retry) return false;
    try {
      permissionDenied =
          await const MethodChannel('app.zremote/network')
              .invokeMethod<bool>('requestAccess') !=
          true;
    } on PlatformException {
      permissionDenied = true;
    }
    if (mounted && permissionDenied) {
      setState(
        () => notice =
            'Bilgisayarları görmek için yerel ağ erişimine izin verin.',
      );
    }
    return !permissionDenied;
  }

  Future<void> refresh() async {
    if (loading ||
        refreshing ||
        viewing ||
        pcs.isEmpty ||
        WidgetsBinding.instance.lifecycleState == AppLifecycleState.paused) {
      return;
    }
    refreshing = true;
    try {
      if (!await access()) return;
      final results = await Future.wait(
        [...pcs].map((pc) async => (pc.origin, await probeComputer(pc.origin))),
      );
      if (!mounted) return;
      bool renamed = false;
      setState(() {
        notice = null;
        for (final (origin, name) in results) {
          final i = pcs.indexWhere((p) => p.origin == origin);
          if (i < 0) continue;
          online[origin] = name != null;
          if (name != null && pcs[i].name != name) {
            pcs[i] = Computer(origin, name);
            renamed = true;
          }
        }
      });
      if (renamed) await save();
    } finally {
      refreshing = false;
    }
  }

  Future<ComputerAddress?> addComputer() async {
    String value = '';
    String? error;
    return showDialog<ComputerAddress>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, update) {
          void submit() {
            try {
              Navigator.pop(ctx, ComputerAddress.parse(value));
            } on FormatException catch (e) {
              update(() => error = e.message);
            }
          }

          return AlertDialog(
            title: const Text('Bilgisayar ekle'),
            scrollable: true,
            content: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                OutlinedButton.icon(
                  icon: const Icon(Icons.qr_code_scanner),
                  label: const Text('QR kodu okut'),
                  onPressed: () async {
                    final scanned = await Navigator.push<ComputerAddress>(
                      ctx,
                      MaterialPageRoute(builder: (_) => const PairScanner()),
                    );
                    if (ctx.mounted && scanned != null) {
                      Navigator.pop(ctx, scanned);
                    }
                  },
                ),
                const SizedBox(height: 12),
                const Text(
                  'Windows uygulamasındaki yerel adresi gir veya eşleştirme bağlantısını yapıştır.',
                ),
                const SizedBox(height: 16),
                TextField(
                  keyboardType: TextInputType.url,
                  autocorrect: false,
                  decoration: InputDecoration(
                    labelText: 'Bilgisayar adresi',
                    hintText: '192.168.1.34:9002',
                    errorText: error,
                  ),
                  onChanged: (s) => value = s,
                  onSubmitted: (_) => submit(),
                ),
              ],
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('Vazgeç'),
              ),
              FilledButton(onPressed: submit, child: const Text('Ekle')),
            ],
          );
        },
      ),
    );
  }

  Future<void> open(String mode, {Computer? computer, bool add = false}) async {
    if (viewing) return;
    ComputerAddress? address;
    if (add || pcs.isEmpty) {
      address = await addComputer();
      if (address == null || !mounted) return;
    } else {
      computer ??= pcs.firstWhere(
        (p) => p.origin == lastUsed,
        orElse: () => pcs.first,
      );
      address = ComputerAddress(computer.origin, null);
    }
    final target = address;
    if (!await access(retry: true) || !mounted) return;
    setState(() {
      viewing = true;
      notice = null;
      lastUsed = target.origin;
      if (pcs.every((p) => p.origin != target.origin)) {
        pcs.add(Computer(target.origin, target.origin.authority));
      }
    });
    try {
      await save();
      if (!mounted) return;
      await Navigator.push<void>(
        context,
        MaterialPageRoute(
          builder: (_) => ComputerControl(
            address: target.controlUri(mode),
            name: computer?.name ?? target.origin.authority,
          ),
        ),
      );
    } finally {
      viewing = false;
      if (mounted) refresh();
    }
  }

  Widget computerList() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            const Expanded(
              child: Text(
                'Cihazlarım',
                style: TextStyle(fontSize: 21, fontWeight: FontWeight.w700),
              ),
            ),
            TextButton.icon(
              onPressed: () => open('kontrol', add: true),
              icon: const Icon(Icons.add),
              label: const Text('Ekle'),
            ),
          ],
        ),
        if (loading)
          const LinearProgressIndicator()
        else if (pcs.isEmpty)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 14),
            child: Text(
              'Henüz kayıtlı bilgisayar yok. Ekle ile ilk bilgisayarınızı bağlayın.',
            ),
          ),
        for (final pc in pcs)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Material(
              color: pc.origin == lastUsed
                  ? const Color(0xfff0ebfc)
                  : Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(16),
                side: BorderSide(color: pc.origin == lastUsed ? brand : border),
              ),
              child: ListTile(
                contentPadding: const EdgeInsets.symmetric(
                  horizontal: 16,
                  vertical: 4,
                ),
                leading: const Icon(Icons.desktop_windows_outlined, size: 32),
                title: Text(pc.name),
                subtitle: Text(
                  switch (online[pc.origin]) {
                    true => '● Çevrimiçi',
                    false => '○ Çevrimdışı',
                    null => 'Durum denetleniyor…',
                  },
                  style: TextStyle(
                    color: online[pc.origin] == true
                        ? const Color(0xff218447)
                        : null,
                  ),
                ),
                trailing: manage && page == 2
                    ? IconButton(
                        tooltip: 'Kaydı kaldır',
                        icon: const Icon(Icons.remove_circle_outline),
                        onPressed: () async {
                          setState(() => pcs.remove(pc));
                          await save();
                        },
                      )
                    : const Icon(Icons.chevron_right),
                onTap: () => open('kontrol', computer: pc),
              ),
            ),
          ),
      ],
    );
  }

  Widget quickRemotes() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Row(
        children: [
          Expanded(
            child: Text(
              page == 0 ? 'Hızlı Kumandalar' : 'Kumandalar',
              style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w700),
            ),
          ),
          if (page == 0)
            TextButton(
              onPressed: () => setState(() => page = 1),
              child: const Text('Tümünü gör →'),
            ),
        ],
      ),
      const SizedBox(height: 6),
      GridView.count(
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        crossAxisCount: 3,
        crossAxisSpacing: 8,
        mainAxisSpacing: 8,
        childAspectRatio: 1.25,
        children: [
          for (final (name, icon, mode) in remotes)
            OutlinedButton(
              style: OutlinedButton.styleFrom(
                padding: EdgeInsets.zero,
                backgroundColor: Colors.white,
                side: const BorderSide(color: border),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(16),
                ),
              ),
              onPressed: () => open(mode),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(
                    icon,
                    size: 27,
                    color: name == 'VLC' ? Colors.deepOrange : brand,
                  ),
                  const SizedBox(height: 6),
                  Text(name),
                ],
              ),
            ),
        ],
      ),
    ],
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Row(
            children: [
              Image.asset(
                'assets/zremote.png',
                width: 42,
                height: 42,
                excludeFromSemantics: true,
              ),
              const SizedBox(width: 12),
              const Text(
                'Z-Remote',
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700),
              ),
              const Spacer(),
              if (page == 2 && pcs.isNotEmpty)
                TextButton(
                  onPressed: () => setState(() => manage = !manage),
                  child: Text(manage ? 'Bitti' : 'Düzenle'),
                ),
            ],
          ),
          const SizedBox(height: 22),
          if (notice != null) Text(notice!),
          if (page == 0) ...[
            const Text(
              'Merhaba',
              style: TextStyle(fontSize: 32, fontWeight: FontWeight.w700),
            ),
            const Text('Bilgisayarlarınıza bağlanın ve kontrol edin.'),
            const SizedBox(height: 24),
          ],
          if (page == 0 || page == 2) computerList(),
          if (page == 0) const SizedBox(height: 20),
          if (page == 0 || page == 1) quickRemotes(),
          if (page == 3) ...[
            const Text(
              'Ayarlar',
              style: TextStyle(fontSize: 24, fontWeight: FontWeight.w700),
            ),
            ListTile(
              leading: const Icon(Icons.computer),
              title: const Text('Kayıtlı bilgisayarları yönet'),
              onTap: () => setState(() => page = 2),
            ),
            ListTile(
              leading: const Icon(Icons.tune),
              title: const Text('İmleç hassasiyeti'),
              subtitle: const Text('Bağlı bilgisayarın kumanda ayarlarını aç'),
              onTap: () => open('ayarlar'),
            ),
            const ListTile(
              leading: Icon(Icons.wifi),
              title: Text('Yerel ağ bağlantısı'),
              subtitle: Text(
                'Telefon ve bilgisayar aynı Wi-Fi ağına bağlı olmalıdır.',
              ),
            ),
          ],
        ],
      ),
    ),
    bottomNavigationBar: NavigationBar(
      selectedIndex: page,
      onDestinationSelected: (i) => setState(() => page = i),
      indicatorColor: const Color(0xffe9e1fd),
      backgroundColor: surface,
      destinations: const [
        NavigationDestination(
          icon: Icon(Icons.home_outlined),
          label: 'Ana Sayfa',
        ),
        NavigationDestination(
          icon: Icon(Icons.grid_view_outlined),
          label: 'Kumandalar',
        ),
        NavigationDestination(icon: Icon(Icons.computer), label: 'Cihazlar'),
        NavigationDestination(
          icon: Icon(Icons.settings_outlined),
          label: 'Ayarlar',
        ),
      ],
    ),
  );
}
