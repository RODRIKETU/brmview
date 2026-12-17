import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_hbb/mobile/boot.dart';
import 'package:flutter_hbb/models/ffi_binding_gate.dart';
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

  test('the FFI binding cannot be read before init publishes it', () {
    final gate = FfiBindingGate<String>();

    expect(gate.isReady, isFalse);
    expect(
      () => gate.value,
      throwsA(
        isA<StateError>().having(
          (error) => error.message,
          'message',
          'FFI binding read before PlatformFFI.init',
        ),
      ),
    );

    gate.publish('ready');
    expect(gate.isReady, isTrue);
    expect(gate.value, 'ready');
  });

  test('init publishes the binding before the first await', () async {
    final gate = FfiBindingGate<int>();
    final order = <String>[];

    await withPublishedBinding<int>(
      open: () {
        order.add('open');
        expect(gate.isReady, isFalse);
        return 1;
      },
      publish: (value) {
        order.add('publish');
        gate.publish(value);
      },
      body: () async {
        order.add('before-await:${gate.value}');
        await Future<void>.delayed(Duration.zero);
        order.add('after-await:${gate.value}');
      },
    );

    expect(order, [
      'open',
      'publish',
      'before-await:1',
      'after-await:1',
    ]);
  });
}
