/// Holds the native FFI binding and refuses reads until [publish].
///
/// iOS startup paints a frame and then awaits path_provider inside
/// `PlatformFFI.init`. Global models read `bind` as soon as that future
/// returns. The binding has to be stored before the first await, or those
/// reads throw `LateInitializationError` on `_ffiBind`.
class FfiBindingGate<T> {
  T? _value;

  bool get isReady => _value != null;

  T get value {
    final current = _value;
    if (current == null) {
      throw StateError('FFI binding read before PlatformFFI.init');
    }
    return current;
  }

  void publish(T value) {
    _value = value;
  }
}

/// Opens the binding, publishes it, and only then runs [body].
///
/// [open] and [publish] run before [body] can await, so a reader scheduled
/// while [body] is waiting still sees the binding.
Future<void> withPublishedBinding<T>({
  required T Function() open,
  required void Function(T binding) publish,
  required Future<void> Function() body,
}) async {
  final binding = open();
  publish(binding);
  await body();
}
