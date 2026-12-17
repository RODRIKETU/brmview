/// Whether the running bundle is outside `/Applications`.
///
/// A copy opened from a disk image (`/Volumes/...`) or from App Translocation
/// (`/private/var/folders/.../AppTranslocation/...`) is not the installed app.
bool macAppIsOutsideApplications(String executablePath) {
  return !executablePath.startsWith('/Applications/');
}

class MacosSetupSnapshot {
  const MacosSetupSnapshot({
    required this.appInApplications,
    required this.screenRecording,
    required this.accessibility,
    required this.inputMonitoring,
    required this.serviceInstalled,
    required this.outgoingOnly,
    required this.serviceStopped,
  });

  final bool appInApplications;
  final bool screenRecording;
  final bool accessibility;
  final bool inputMonitoring;
  final bool serviceInstalled;
  final bool outgoingOnly;
  final bool serviceStopped;

  bool get locationBlocks => !appInApplications;

  bool get screenBlocks => !outgoingOnly && !screenRecording;

  bool get accessibilityBlocks => !outgoingOnly && !accessibility;

  bool get inputBlocks => !inputMonitoring;

  /// The login service can be installed only for the copy in `/Applications`.
  /// A service the user turned off is not treated as missing.
  bool get serviceBlocks =>
      !outgoingOnly &&
      !serviceStopped &&
      appInApplications &&
      !serviceInstalled;

  bool get hasPending =>
      locationBlocks ||
      screenBlocks ||
      accessibilityBlocks ||
      inputBlocks ||
      serviceBlocks;
}
