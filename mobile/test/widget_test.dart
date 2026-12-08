import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:z_remote/computer.dart';
import 'package:z_remote/main.dart';

void main() {
  test('PIN yalnızca geçici eşleştirme adresinde bulunur', () {
    final target = ComputerAddress.parse('192.168.1.42:9002/?pin=123456');
    expect(target.controlUri('medya').fragment, 'medya');
    expect(target.controlUri('medya').queryParameters['pin'], '123456');
    expect(
      Computer(target.origin, 'Masaüstü').toJson()['origin'],
      'http://192.168.1.42:9002',
    );
    expect(() => ComputerAddress.parse('file:///test'), throwsFormatException);
  });

  testWidgets('Boş kayıt listesi ve kumanda kütüphanesi', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(const RemoteApp());
    await tester.pumpAndSettle();
    expect(find.text('Merhaba'), findsOneWidget);
    expect(find.text('Cihazlarım'), findsOneWidget);
    await tester.tap(find.text('Tümünü gör →'));
    await tester.pumpAndSettle();
    expect(find.text('VLC'), findsOneWidget);
    expect(find.text('OBS'), findsOneWidget);
    expect(find.text('Merhaba'), findsNothing);
  });
}
