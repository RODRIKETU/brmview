import 'dart:async';
import 'dart:developer' as developer;

import 'package:flutter/material.dart';

const bootTimeout = Duration(seconds: 12);

/// Awaits one native startup step and fails it if the channel never answers.
Future<T> bootStep<T>(
  String name,
  Future<T> action, {
  Duration timeout = bootTimeout,
}) {
  debugPrint('boot step $name');
  developer.log('start $name', name: 'brmview.boot');
  return action.timeout(
    timeout,
    onTimeout: () => throw TimeoutException(name, timeout),
  );
}

/// Shown before native init, and again if that init never finishes.
/// The background stays light so a painted frame is visible on a dark phone.
class BootScreen extends StatelessWidget {
  const BootScreen({super.key, required this.message, this.failed = false});

  final String message;
  final bool failed;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      home: Scaffold(
        backgroundColor: const Color(0xFFFFF3C4),
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  failed ? 'Não abriu' : 'BRM View',
                  style: const TextStyle(
                    color: Colors.black,
                    fontSize: 28,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 16),
                Text(
                  message,
                  style: const TextStyle(color: Colors.black, fontSize: 16),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
