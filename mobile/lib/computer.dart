import 'dart:async';
import 'dart:convert';
import 'dart:io';

class Computer {
  const Computer(this.origin, this.name);

  final Uri origin;
  final String name;

  Map<String, String> toJson() => {'origin': origin.origin, 'name': name};

  static Computer? fromJson(Object? value) {
    if (value is! Map ||
        value['name'] is! String ||
        value['origin'] is! String) {
      return null;
    }
    try {
      final target = ComputerAddress.parse(value['origin'] as String);
      return Computer(target.origin, value['name'] as String);
    } on FormatException {
      return null;
    }
  }
}

class ComputerAddress {
  const ComputerAddress(this.origin, this.pin);

  final Uri origin;
  final String? pin;

  static ComputerAddress parse(String input) {
    final text = input.trim();
    const invalid = FormatException('Geçerli bir bilgisayar adresi girin.');
    if (text.isEmpty || text.contains(RegExp(r'\s'))) throw invalid;
    final address = Uri.tryParse(text.contains('://') ? text : 'http://$text');
    if (address == null ||
        !{'http', 'https'}.contains(address.scheme) ||
        address.host.isEmpty ||
        address.userInfo.isNotEmpty ||
        (address.path.isNotEmpty && address.path != '/') ||
        address.port < 1 ||
        address.port > 65535) {
      throw invalid;
    }
    final pin = address.queryParameters['pin'];
    if (pin != null && !RegExp(r'^[0-9]{6}$').hasMatch(pin)) {
      throw const FormatException('PIN kodu altı rakam olmalıdır.');
    }
    return ComputerAddress(Uri.parse(address.origin), pin);
  }

  Uri controlUri(String mode) => origin.replace(
    path: '/',
    queryParameters: {'uygulama': '1', 'pin': ?pin},
    fragment: mode,
  );
}

Future<String?> probeComputer(Uri origin) async {
  final client = HttpClient()..connectionTimeout = const Duration(seconds: 3);
  try {
    Future<String?> fetch() async {
      final request = await client.getUrl(origin.resolve('/api/info'));
      request.followRedirects = false;
      final response = await request.close();
      if (response.statusCode != 200) return null;
      final bytes = <int>[];
      await for (final chunk in response) {
        if (bytes.length + chunk.length > 8192) return null;
        bytes.addAll(chunk);
      }
      final data = jsonDecode(utf8.decode(bytes));
      if (data is! Map ||
          data['name'] is! String ||
          data['os'] is! String ||
          data['version'] is! String) {
        return null;
      }
      final name = (data['name'] as String).trim();
      return name.isEmpty ? null : name;
    }

    return await fetch().timeout(const Duration(seconds: 4));
  } on IOException {
    return null;
  } on FormatException {
    return null;
  } on TimeoutException {
    return null;
  } finally {
    client.close(force: true);
  }
}
