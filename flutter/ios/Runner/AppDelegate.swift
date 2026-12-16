import UIKit
import Flutter
import AVFoundation
import os

private let bootLog = Logger(subsystem: "com.digmidia.brmview", category: "boot")

@main
@objc class AppDelegate: FlutterAppDelegate, FlutterImplicitEngineDelegate {
  private var pluginsRegistered = false

  override func application(
    _ application: UIApplication,
    didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
  ) -> Bool {
    do {
      // Mix remote audio with other apps while still respecting silent mode.
      try AVAudioSession.sharedInstance().setCategory(.ambient)
    } catch {
      NSLog("Failed to configure audio mixing: %@", error.localizedDescription)
    }
    dummyMethodToEnforceBundling();
    // The storyboard FlutterViewController creates its engine before this
    // method, and Flutter 3.44 runs Dart from that engine's viewDidLoad.
    // Plugins have to be on that engine already, via the callback below.
    // Registering only here is too late: the first method channel never
    // answers and Dart never reaches runApp.
    if !pluginsRegistered {
      bootLog.error("implicit engine callback did not register plugins; registering on the app delegate")
      GeneratedPluginRegistrant.register(with: self)
      pluginsRegistered = true
    }
    bootLog.info("didFinishLaunching state=\(application.applicationState.rawValue, privacy: .public)")
    return super.application(application, didFinishLaunchingWithOptions: launchOptions)
  }

  func didInitializeImplicitFlutterEngine(_ engineBridge: FlutterImplicitEngineBridge) {
    GeneratedPluginRegistrant.register(with: engineBridge.pluginRegistry)
    pluginsRegistered = true
    bootLog.info("plugins registered on the implicit engine")
  }

  public func dummyMethodToEnforceBundling() {
      dummy_method_to_enforce_bundling();
    session_get_rgba(nil, 0);
  }
}
