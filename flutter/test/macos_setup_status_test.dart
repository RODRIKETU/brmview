import 'package:flutter_hbb/desktop/pages/macos_setup_status.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('a bundle outside Applications is not installed', () {
    expect(
      macAppIsOutsideApplications(
          '/Volumes/BRM View/BRMView.app/Contents/MacOS/BRMView'),
      isTrue,
    );
    expect(
      macAppIsOutsideApplications(
          '/private/var/folders/ab/xyz/T/AppTranslocation/ABC/d/BRMView.app/Contents/MacOS/BRMView'),
      isTrue,
    );
    expect(
      macAppIsOutsideApplications(
          '/Users/me/Downloads/BRMView.app/Contents/MacOS/BRMView'),
      isTrue,
    );
    expect(
      macAppIsOutsideApplications(
          '/Applications/BRMView.app/Contents/MacOS/BRMView'),
      isFalse,
    );
  });

  test('host setup stays pending until every required item is granted', () {
    const missingScreen = MacosSetupSnapshot(
      appInApplications: true,
      screenRecording: false,
      accessibility: true,
      inputMonitoring: true,
      serviceInstalled: true,
      outgoingOnly: false,
      serviceStopped: false,
    );
    expect(missingScreen.hasPending, isTrue);
    expect(missingScreen.screenBlocks, isTrue);

    const ready = MacosSetupSnapshot(
      appInApplications: true,
      screenRecording: true,
      accessibility: true,
      inputMonitoring: true,
      serviceInstalled: true,
      outgoingOnly: false,
      serviceStopped: false,
    );
    expect(ready.hasPending, isFalse);
  });

  test('a stopped service and an outgoing-only client do not block setup', () {
    const stopped = MacosSetupSnapshot(
      appInApplications: true,
      screenRecording: true,
      accessibility: true,
      inputMonitoring: true,
      serviceInstalled: false,
      outgoingOnly: false,
      serviceStopped: true,
    );
    expect(stopped.serviceBlocks, isFalse);
    expect(stopped.hasPending, isFalse);

    const outside = MacosSetupSnapshot(
      appInApplications: false,
      screenRecording: true,
      accessibility: true,
      inputMonitoring: true,
      serviceInstalled: false,
      outgoingOnly: false,
      serviceStopped: false,
    );
    expect(outside.locationBlocks, isTrue);
    expect(outside.serviceBlocks, isFalse);

    const outgoing = MacosSetupSnapshot(
      appInApplications: true,
      screenRecording: false,
      accessibility: false,
      inputMonitoring: true,
      serviceInstalled: false,
      outgoingOnly: true,
      serviceStopped: false,
    );
    expect(outgoing.hasPending, isFalse);
  });
}
