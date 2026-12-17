import 'dart:async';
import 'dart:developer' as developer;

import 'package:flutter/material.dart';

const bootTimeout = Duration(seconds: 12);

const bootSplashIntro = Duration(milliseconds: 700);

const bootSplashLogoKey = ValueKey('boot-splash-logo');
const bootSplashProgressKey = ValueKey('boot-splash-progress');

const bootSplashLight = Color(0xFFFFFFFF);
const bootSplashDark = Color(0xFF18191E);
const bootSplashAccent = Color(0xFF0071FF);

const _bootSplashScaleBegin = 0.92;
const _bootSplashLightLogo = 'assets/logo_light.png';
const _bootSplashDarkLogo = 'assets/logo_dark.png';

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

/// Paints the splash, then runs [boot] after that frame.
///
/// The first frame has to land before any native call. On iOS with Flutter
/// 3.44 a channel invoked before its plugin is registered never completes,
/// and the launch storyboard stays up.
void showSplashThen(Future<void> Function() boot) {
  runApp(const BootScreen(message: 'Iniciando'));
  WidgetsBinding.instance.addPostFrameCallback((_) {
    unawaited(boot());
  });
}

/// Shown before native init, and again if that init never finishes.
///
/// Loading paints the logomarca. Failure keeps the light diagnostic screen
/// so a painted frame is visible on a dark phone.
class BootScreen extends StatelessWidget {
  const BootScreen({super.key, required this.message, this.failed = false});

  final String message;
  final bool failed;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      home: failed ? _BootFailure(message: message) : const BootSplash(),
    );
  }
}

class _BootFailure extends StatelessWidget {
  const _BootFailure({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFFFF3C4),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Não abriu',
                style: TextStyle(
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
    );
  }
}

class BootSplash extends StatelessWidget {
  const BootSplash({super.key});

  @override
  Widget build(BuildContext context) {
    final dark = MediaQuery.platformBrightnessOf(context) == Brightness.dark;
    final reduceMotion = MediaQuery.of(context).disableAnimations;
    final logo = dark ? _bootSplashDarkLogo : _bootSplashLightLogo;
    return Scaffold(
      backgroundColor: dark ? bootSplashDark : bootSplashLight,
      body: SafeArea(
        child: Semantics(
          label: 'Iniciando',
          child: Center(
            child: reduceMotion
                ? _BootMark(logo: logo, intro: 1, animateProgress: false)
                : _BootMarkMotion(logo: logo),
          ),
        ),
      ),
    );
  }
}

class _BootMarkMotion extends StatefulWidget {
  const _BootMarkMotion({required this.logo});

  final String logo;

  @override
  State<_BootMarkMotion> createState() => _BootMarkMotionState();
}

class _BootMarkMotionState extends State<_BootMarkMotion>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: bootSplashIntro,
    )..forward();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _controller,
      builder: (context, _) {
        final t = Curves.easeOutCubic.transform(_controller.value);
        return _BootMark(
          logo: widget.logo,
          intro: t,
          animateProgress: true,
        );
      },
    );
  }
}

class _BootMark extends StatelessWidget {
  const _BootMark({
    required this.logo,
    required this.intro,
    required this.animateProgress,
  });

  final String logo;
  final double intro;
  final bool animateProgress;

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;
    final logoWidth = width > 288 ? 240.0 : width - 48;
    final shown = intro.clamp(0.0, 1.0).toDouble();
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Opacity(
          opacity: shown,
          child: Transform.scale(
            scale: _bootSplashScaleBegin + (1 - _bootSplashScaleBegin) * shown,
            child: Image.asset(
              logo,
              key: bootSplashLogoKey,
              width: logoWidth,
              fit: BoxFit.contain,
              filterQuality: FilterQuality.medium,
              semanticLabel: 'BRM View',
            ),
          ),
        ),
        const SizedBox(height: 28),
        animateProgress
            ? const SizedBox(
                key: bootSplashProgressKey,
                width: 22,
                height: 22,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                  color: bootSplashAccent,
                ),
              )
            : const SizedBox(
                key: bootSplashProgressKey,
                width: 22,
                height: 22,
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    border: Border.fromBorderSide(
                      BorderSide(color: Color(0x730071FF), width: 2),
                    ),
                  ),
                ),
              ),
      ],
    );
  }
}
