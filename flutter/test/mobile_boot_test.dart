import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_hbb/mobile/boot.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('bootStep returns the value of a finished step', () async {
    expect(await bootStep('ok', Future.value(2)), 2);
  });

  test('bootStep fails when the step does not answer', () {
    expect(
      bootStep(
        'librustdesk',
        Completer<int>().future,
        timeout: const Duration(milliseconds: 20),
      ),
      throwsA(
        isA<TimeoutException>().having(
          (error) => error.message,
          'message',
          'librustdesk',
        ),
      ),
    );
  });

  testWidgets('a failed boot paints the error on a light screen', (
    tester,
  ) async {
    await tester.pumpWidget(
      const BootScreen(message: 'librustdesk', failed: true),
    );

    expect(find.text('Não abriu'), findsOneWidget);
    expect(find.text('librustdesk'), findsOneWidget);
    final scaffold = tester.widget<Scaffold>(find.byType(Scaffold));
    expect(scaffold.backgroundColor, const Color(0xFFFFF3C4));
  });
}
