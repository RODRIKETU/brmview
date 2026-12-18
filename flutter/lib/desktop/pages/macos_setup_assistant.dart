import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_hbb/common.dart' hide Dialog;
import 'package:flutter_hbb/desktop/pages/macos_setup_status.dart';
import 'package:flutter_hbb/models/platform_model.dart';
import 'package:flutter_hbb/models/state_model.dart';
import 'package:get/get.dart';
import 'package:url_launcher/url_launcher.dart';

const _screenCaptureSettings =
    'x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture';
const _accessibilitySettings =
    'x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility';
const _inputMonitoringSettings =
    'x-apple.systempreferences:com.apple.preference.security?Privacy_ListenEvent';

MacosSetupSnapshot currentMacosSetupSnapshot({required bool serviceStopped}) {
  final outgoingOnly = bind.isOutgoingOnly();
  return MacosSetupSnapshot(
    appInApplications:
        !macAppIsOutsideApplications(Platform.resolvedExecutable),
    screenRecording: bind.mainIsCanScreenRecording(prompt: false),
    accessibility: bind.mainIsProcessTrusted(prompt: false),
    inputMonitoring: bind.mainIsCanInputMonitoring(prompt: false),
    serviceInstalled: bind.mainIsInstalledDaemon(prompt: false),
    outgoingOnly: outgoingOnly,
    serviceStopped: serviceStopped,
  );
}

bool macSetupHasPending({required bool serviceStopped}) {
  return currentMacosSetupSnapshot(serviceStopped: serviceStopped).hasPending;
}

Future<void> showMacosSetupAssistant(BuildContext context) {
  return showDialog<void>(
    context: context,
    builder: (context) => const MacosSetupAssistantDialog(),
  );
}

class MacosSetupAssistantDialog extends StatefulWidget {
  const MacosSetupAssistantDialog({super.key});

  @override
  State<MacosSetupAssistantDialog> createState() =>
      _MacosSetupAssistantDialogState();
}

class _MacosSetupAssistantDialogState extends State<MacosSetupAssistantDialog>
    with WidgetsBindingObserver {
  Timer? _timer;
  Worker? _focusWorker;
  MacosSetupSnapshot? _snapshot;

  bool get _serviceStopped {
    if (Get.isRegistered<RxBool>(tag: 'stop-service')) {
      return Get.find<RxBool>(tag: 'stop-service').value;
    }
    return false;
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _snapshot = currentMacosSetupSnapshot(serviceStopped: _serviceStopped);
    _timer = Timer.periodic(const Duration(seconds: 1), (_) => _refresh());
    _focusWorker = ever(stateGlobal.isFocused, (focused) {
      if (focused == true) {
        _refresh();
      }
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    _focusWorker?.dispose();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _refresh();
    }
  }

  void _refresh() {
    if (!mounted) {
      return;
    }
    setState(() {
      _snapshot = currentMacosSetupSnapshot(serviceStopped: _serviceStopped);
    });
  }

  Future<void> _open(String url) async {
    await launchUrl(Uri.parse(url));
  }

  Future<void> _repair() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(translate('Repair permissions')),
        content: Text(translate(
            'This clears the saved Screen Recording entry for BRM View, then opens Settings so you can allow it again.')),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(translate('Cancel')),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(translate('Repair')),
          ),
        ],
      ),
    );
    if (confirmed != true) {
      return;
    }
    await bind.mainSetCommon(key: 'macos-reset-screen-capture', value: '');
    await _open(_screenCaptureSettings);
    _refresh();
  }

  @override
  Widget build(BuildContext context) {
    final snapshot = _snapshot!;
    final rows = <Widget>[
      _row(
        title: 'App in Applications',
        detail:
            'Move BRM View into the Applications folder. If you opened it from a download or a disk image, drag it to Applications and open it from there.',
        granted: snapshot.appInApplications,
      ),
      if (!snapshot.outgoingOnly)
        _row(
          title: 'Screen recording',
          detail: 'Allow screen recording so a technician can see this Mac.',
          granted: snapshot.screenRecording,
          action: 'Open Settings',
          onAction: () {
            bind.mainIsCanScreenRecording(prompt: true);
            _open(_screenCaptureSettings);
          },
        ),
      if (!snapshot.outgoingOnly)
        _row(
          title: 'Accessibility',
          detail:
              'Allow Accessibility so a technician can control the mouse and keyboard.',
          granted: snapshot.accessibility,
          action: 'Open Settings',
          onAction: () {
            bind.mainIsProcessTrusted(prompt: true);
            _open(_accessibilitySettings);
          },
        ),
      _row(
        title: 'Input monitoring',
        detail: 'Allow input monitoring so keyboard shortcuts work.',
        granted: snapshot.inputMonitoring,
        action: 'Open Settings',
        onAction: () {
          bind.mainIsCanInputMonitoring(prompt: true);
          _open(_inputMonitoringSettings);
        },
      ),
      if (!snapshot.outgoingOnly)
        _row(
          title: 'Startup service',
          detail: !snapshot.appInApplications
              ? 'Move BRM View to Applications before installing the service.'
              : snapshot.serviceStopped && !snapshot.serviceInstalled
                  ? 'Startup service is turned off in Settings.'
                  : 'Starts BRM View when you sign in.',
          granted: snapshot.serviceInstalled,
          action: 'Install service',
          onAction: snapshot.appInApplications
              ? () {
                  bind.mainIsInstalledDaemon(prompt: true);
                  _refresh();
                }
              : null,
        ),
    ];

    return Dialog(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 520, maxHeight: 640),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(24, 20, 24, 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                translate('Set up BRM View'),
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: 8),
              Text(
                translate(snapshot.hasPending
                    ? 'macOS still needs setup before BRM View can be used.'
                    : 'BRM View is ready on this Mac.'),
              ),
              const SizedBox(height: 12),
              Flexible(
                child: ListView(
                  shrinkWrap: true,
                  children: rows,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                translate(
                    'macOS applies Screen Recording after BRM View restarts.'),
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const SizedBox(height: 8),
              Wrap(
                alignment: WrapAlignment.end,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 8,
                children: [
                  TextButton(
                    onPressed: _repair,
                    child: Text(translate('Repair permissions')),
                  ),
                  OutlinedButton(
                    onPressed: () {
                      unawaited(bind.mainSetCommon(
                          key: 'macos-restart-agent', value: ''));
                    },
                    child: Text(translate('Restart BRM View and service')),
                  ),
                  TextButton(
                    onPressed: () => Navigator.pop(context),
                    child: Text(translate('Close')),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _row({
    required String title,
    required String detail,
    required bool granted,
    String? action,
    VoidCallback? onAction,
  }) {
    final statusColor = granted ? Colors.green.shade700 : Colors.orange.shade800;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            granted ? Icons.check_circle : Icons.radio_button_unchecked,
            color: statusColor,
            size: 20,
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        translate(title),
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                    Text(
                      translate(granted ? 'Granted' : 'Pending'),
                      style: TextStyle(color: statusColor, fontSize: 12),
                    ),
                  ],
                ),
                const SizedBox(height: 2),
                Text(translate(detail), style: Theme.of(context).textTheme.bodySmall),
                if (action != null)
                  Align(
                    alignment: Alignment.centerLeft,
                    child: TextButton(
                      onPressed: onAction,
                      child: Text(translate(action)),
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
