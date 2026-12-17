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

  testWidgets('the splash shows the logomarca while boot runs', (tester) async {
    final gate = Completer<void>();
    var started = false;
    showSplashThen(() async {
      started = true;
      await gate.future;
      runApp(const MaterialApp(home: Text('ready')));
    });

    expect(started, isFalse);
    await tester.pump();
    expect(started, isTrue);
    expect(find.byKey(bootSplashLogoKey), findsOneWidget);
    expect(find.text('ready'), findsNothing);
    expect(find.text('Não abriu'), findsNothing);

    gate.complete();
    await tester.pump();
    await tester.pump();
    expect(find.text('ready'), findsOneWidget);
    expect(find.byKey(bootSplashLogoKey), findsNothing);
  });

  testWidgets('the logomarca fades and scales in', (tester) async {
    await tester.pumpWidget(const BootScreen(message: 'Iniciando'));

    expect(_logoOpacity(tester), 0);
    expect(_logoScale(tester), closeTo(0.92, 0.001));
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(_logoAsset(tester), 'assets/logo_light.png');
    expect(
      tester.widget<Scaffold>(find.byType(Scaffold)).backgroundColor,
      bootSplashLight,
    );

    await tester.pump(bootSplashIntro);
    expect(_logoOpacity(tester), 1);
    expect(_logoScale(tester), closeTo(1, 0.001));
    expect(find.byKey(bootSplashLogoKey), findsOneWidget);
  });

  testWidgets('dark mode keeps the logomarca on the app background', (
    tester,
  ) async {
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    addTearDown(tester.platformDispatcher.clearPlatformBrightnessTestValue);

    await tester.pumpWidget(const BootScreen(message: 'Iniciando'));
    await tester.pump(bootSplashIntro);

    expect(_logoAsset(tester), 'assets/logo_dark.png');
    expect(
      tester.widget<Scaffold>(find.byType(Scaffold)).backgroundColor,
      bootSplashDark,
    );
  });

  testWidgets('reduce motion shows the logomarca still', (tester) async {
    tester.platformDispatcher.accessibilityFeaturesTestValue =
        const FakeAccessibilityFeatures(disableAnimations: true);
    addTearDown(
      tester.platformDispatcher.clearAccessibilityFeaturesTestValue,
    );

    await tester.pumpWidget(const BootScreen(message: 'Iniciando'));

    expect(find.byKey(bootSplashLogoKey), findsOneWidget);
    expect(_logoOpacity(tester), 1);
    expect(_logoScale(tester), closeTo(1, 0.001));
    expect(find.byType(CircularProgressIndicator), findsNothing);
    expect(find.byKey(bootSplashProgressKey), findsOneWidget);
    expect(find.bySemanticsLabel('Iniciando'), findsOneWidget);

    await tester.pump(bootSplashIntro);
    expect(_logoOpacity(tester), 1);
    expect(_logoScale(tester), closeTo(1, 0.001));
  });
}

double _logoOpacity(WidgetTester tester) {
  return tester
      .widgetList<Opacity>(
        find.ancestor(
          of: find.byKey(bootSplashLogoKey),
          matching: find.byType(Opacity),
        ),
      )
      .first
      .opacity;
}

double _logoScale(WidgetTester tester) {
  // Transform.scale leaves 1 on Z, so the largest axis is not the logo scale.
  return tester
      .widgetList<Transform>(
        find.ancestor(
          of: find.byKey(bootSplashLogoKey),
          matching: find.byType(Transform),
        ),
      )
      .first
      .transform
      .storage[0];
}

String _logoAsset(WidgetTester tester) {
  final image = tester.widget<Image>(find.byKey(bootSplashLogoKey));
  return (image.image as AssetImage).assetName;
}
