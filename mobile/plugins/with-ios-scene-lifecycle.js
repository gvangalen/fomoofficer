// SDK54 bounded compatibility migration; native Expo scene support starts SDK57/58.
// https://github.com/expo/fyi/blob/main/ios-scene-lifecycle.md
const { withAppDelegate, withInfoPlist } = require('@expo/config-plugins');
const { isDeepStrictEqual } = require('node:util');
const MARKER = '// Fomo Officer SDK54 single-scene lifecycle';
const LEGACY_START = `#if os(iOS) || os(tvOS)
    window = UIWindow(frame: UIScreen.main.bounds)
    factory.startReactNative(
      withModuleName: "main",
      in: window,
      launchOptions: launchOptions)
#endif`;
const DEFERRED_START = `    // UIKit creates the scene window after application launch.
    sceneLaunchOptions = launchOptions`;
const CONFIGURATION = `
  public func application(
    _ application: UIApplication,
    configurationForConnecting connectingSceneSession: UISceneSession,
    options: UIScene.ConnectionOptions
  ) -> UISceneConfiguration {
    let configuration = UISceneConfiguration(name: "Fomo Officer", sessionRole: connectingSceneSession.role)
    configuration.delegateClass = FomoOfficerSceneDelegate.self
    return configuration
  }
`;
const SCENE = `
${MARKER}
@objc(FomoOfficerSceneDelegate)
class FomoOfficerSceneDelegate: UIResponder, UIWindowSceneDelegate {
  var window: UIWindow?

  func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options connectionOptions: UIScene.ConnectionOptions) {
    guard let windowScene = scene as? UIWindowScene,
          let appDelegate = UIApplication.shared.delegate as? AppDelegate,
          let factory = appDelegate.reactNativeFactory else { return }
    if let existingWindow = appDelegate.window, existingWindow.rootViewController != nil {
      existingWindow.windowScene = windowScene
      window = existingWindow
      existingWindow.makeKeyAndVisible()
    } else {
      var options = appDelegate.sceneLaunchOptions ?? [:]
      if let urlContext = connectionOptions.urlContexts.first {
        options[.url] = urlContext.url
        appDelegate.sceneInitialURL = urlContext.url
      }
      if let activity = connectionOptions.userActivities.first {
        options[.userActivityDictionary] = [
          UIApplication.LaunchOptionsKey.userActivityType.rawValue: activity.activityType,
          "UIApplicationLaunchOptionsUserActivityKey": activity
        ]
        appDelegate.sceneInitialActivity = activity
      }
      let sceneWindow = UIWindow(windowScene: windowScene)
      window = sceneWindow
      appDelegate.window = sceneWindow
      factory.startReactNative(withModuleName: "main", in: sceneWindow, launchOptions: options)
      appDelegate.sceneLaunchOptions = nil
    }
    forwardURLs(connectionOptions.urlContexts)
    for activity in connectionOptions.userActivities {
      self.scene(scene, continue: activity)
    }
  }

  func scene(_ scene: UIScene, openURLContexts URLContexts: Set<UIOpenURLContext>) {
    forwardURLs(URLContexts)
  }

  private func forwardURLs(_ contexts: Set<UIOpenURLContext>) {
    guard let delegate = UIApplication.shared.delegate as? AppDelegate else { return }
    for context in contexts {
      var options: [UIApplication.OpenURLOptionsKey: Any] = [.openInPlace: context.options.openInPlace]
      if let source = context.options.sourceApplication { options[.sourceApplication] = source }
      if let annotation = context.options.annotation { options[.annotation] = annotation }
      _ = delegate.application(UIApplication.shared, open: context.url, options: options)
    }
  }

  func scene(_ scene: UIScene, continue userActivity: NSUserActivity) {
    guard let delegate = UIApplication.shared.delegate as? AppDelegate else { return }
    _ = delegate.application(UIApplication.shared, continue: userActivity, restorationHandler: { _ in })
  }

  func sceneDidBecomeActive(_ scene: UIScene) {
    (UIApplication.shared.delegate as? AppDelegate)?.applicationDidBecomeActive(UIApplication.shared)
  }
  func sceneWillResignActive(_ scene: UIScene) {
    (UIApplication.shared.delegate as? AppDelegate)?.applicationWillResignActive(UIApplication.shared)
  }
  func sceneWillEnterForeground(_ scene: UIScene) {
    (UIApplication.shared.delegate as? AppDelegate)?.applicationWillEnterForeground(UIApplication.shared)
  }
  func sceneDidEnterBackground(_ scene: UIScene) {
    (UIApplication.shared.delegate as? AppDelegate)?.applicationDidEnterBackground(UIApplication.shared)
  }
}
`;
function migrateAppDelegate(source, version) {
  if (version !== '54.0.38') throw new Error('Review scene lifecycle migration before changing Expo SDK 54.0.38.');
  if (source.includes(MARKER)) {
    if (!source.includes(SCENE) || !source.includes(CONFIGURATION) || !source.includes(DEFERRED_START) || source.includes(LEGACY_START) || !source.includes('if sceneInitialURL == url {') || !source.includes('if sceneInitialActivity === userActivity {')) throw new Error('Unexpected modified scene lifecycle source.');
    return source;
  }
  if (source.split(LEGACY_START).length !== 2 || source.split('  // Linking API').length !== 2 || source.split('  var window: UIWindow?').length !== 2 || !source.includes('public class AppDelegate: ExpoAppDelegate') || !source.includes('bindReactNativeFactory(factory)') || !source.includes('return super.application(app, open: url, options: options) || RCTLinkingManager.application(app, open: url, options: options)') || !source.includes('let result = RCTLinkingManager.application(application, continue: userActivity, restorationHandler: restorationHandler)')) {
    throw new Error('Unknown Expo AppDelegate template; refusing scene migration.');
  }
  return source.replace('  var window: UIWindow?', '  var window: UIWindow?\n  var sceneLaunchOptions: [UIApplication.LaunchOptionsKey: Any]?\n  var sceneInitialURL: URL?\n  var sceneInitialActivity: NSUserActivity?')
    .replace(LEGACY_START, DEFERRED_START).replace('  // Linking API', CONFIGURATION + '\n  // Linking API')
    .replace('    return super.application(app, open: url, options: options) || RCTLinkingManager.application(app, open: url, options: options)', `    // Cold links are already supplied to React Native through launchOptions.
    if sceneInitialURL == url {
      sceneInitialURL = nil
      return super.application(app, open: url, options: options)
    }
    return super.application(app, open: url, options: options) || RCTLinkingManager.application(app, open: url, options: options)`)
    .replace('    let result = RCTLinkingManager.application(application, continue: userActivity, restorationHandler: restorationHandler)', `    if sceneInitialActivity === userActivity {
      sceneInitialActivity = nil
      return super.application(application, continue: userActivity, restorationHandler: restorationHandler)
    }
    let result = RCTLinkingManager.application(application, continue: userActivity, restorationHandler: restorationHandler)`) + SCENE;
}
function sceneManifest() {
  return { UIApplicationSupportsMultipleScenes: false, UISceneConfigurations: {
    UIWindowSceneSessionRoleApplication: [{ UISceneConfigurationName: 'Fomo Officer', UISceneDelegateClassName: 'FomoOfficerSceneDelegate' }],
  } };
}
function checkedSceneManifest(current) {
  const manifest = sceneManifest();
  // Expo's plist parser produces null-prototype dictionaries. Compare values,
  // retaining exact keys and types, rather than JavaScript object prototypes.
  if (current && !isDeepStrictEqual(JSON.parse(JSON.stringify(current)), manifest)) throw new Error('Existing scene manifest requires manual review.');
  return manifest;
}
function withIosSceneLifecycle(config) {
  const version = require('expo/package.json').version;
  if (require('react-native/package.json').version !== '0.81.5') throw new Error('Review scene migration before upgrading React Native 0.81.5.');
  config = withAppDelegate(config, mod => {
    if (mod.modResults.language !== 'swift') throw new Error('Scene migration requires the SDK54 Swift AppDelegate.');
    mod.modResults.contents = migrateAppDelegate(mod.modResults.contents, version);
    return mod;
  });
  return withInfoPlist(config, mod => {
    mod.modResults.UIApplicationSceneManifest = checkedSceneManifest(mod.modResults.UIApplicationSceneManifest);
    return mod;
  });
}
module.exports = withIosSceneLifecycle;
module.exports.migrateAppDelegate = migrateAppDelegate;
module.exports.sceneManifest = sceneManifest;
module.exports.checkedSceneManifest = checkedSceneManifest;
