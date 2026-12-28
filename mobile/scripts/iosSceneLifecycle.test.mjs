import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { migrateAppDelegate, sceneManifest, checkedSceneManifest } = require('../plugins/with-ios-scene-lifecycle.js');
const original = readFileSync(new URL('./fixtures/expo54-AppDelegate.swift', import.meta.url), 'utf8');

test('SDK54 initializes Expo before scene connection and starts RN once into the scene window', () => {
  const result = migrateAppDelegate(original, '54.0.38');
  const appLaunch = result.slice(result.indexOf('didFinishLaunchingWithOptions'), result.indexOf('// Linking API'));
  assert.match(appLaunch, /bindReactNativeFactory\(factory\)/);
  assert.match(appLaunch, /return super.application\(application, didFinishLaunchingWithOptions: launchOptions\)/);
  assert.doesNotMatch(appLaunch, /startReactNative|UIWindow\(frame:/);
  assert.match(result, /UIWindow\(windowScene: windowScene\)/);
  assert.match(result, /appDelegate.window = sceneWindow/);
  assert.equal((result.match(/factory.startReactNative/g) || []).length, 1);
  assert.match(result, /existingWindow.rootViewController != nil/);
  assert.equal(migrateAppDelegate(result, '54.0.38'), result);
});

test('cold URL/activity use launchOptions and consume duplicate event forwarding exactly once', () => {
  const result = migrateAppDelegate(original, '54.0.38');
  assert.match(result, /options\[.url\] = urlContext.url/);
  assert.match(result, /UIApplication.LaunchOptionsKey.userActivityType.rawValue: activity.activityType/);
  assert.match(result, /"UIApplicationLaunchOptionsUserActivityKey": activity/);
  assert.match(result, /if sceneInitialURL == url \{\n      sceneInitialURL = nil\n      return super.application/);
  assert.match(result, /if sceneInitialActivity === userActivity \{\n      sceneInitialActivity = nil\n      return super.application/);
  assert.match(result, /delegate.application\(UIApplication.shared, open: context.url, options: options\)/);
  assert.match(result, /delegate.application\(UIApplication.shared, continue: userActivity, restorationHandler:/);
  const scene = result.slice(result.indexOf('class FomoOfficerSceneDelegate'));
  assert.doesNotMatch(scene, /RCTLinkingManager/);
  for (const event of ['applicationDidBecomeActive', 'applicationWillResignActive', 'applicationWillEnterForeground', 'applicationDidEnterBackground']) {
    assert.match(scene, new RegExp(event + '\\(UIApplication.shared\\)'));
  }
});

test('single scene resolves ObjC delegate and unsupported versions/templates fail closed', () => {
  const manifest = sceneManifest();
  assert.equal(manifest.UIApplicationSupportsMultipleScenes, false);
  assert.deepEqual(manifest.UISceneConfigurations.UIWindowSceneSessionRoleApplication, [
    { UISceneConfigurationName: 'Fomo Officer', UISceneDelegateClassName: 'FomoOfficerSceneDelegate' },
  ]);
  assert.match(migrateAppDelegate(original, '54.0.38'), /@objc\(FomoOfficerSceneDelegate\)/);
  assert.throws(() => migrateAppDelegate(original, '58.0.0'));
  assert.throws(() => migrateAppDelegate(original.replace('window = UIWindow(frame:', 'window = ChangedWindow(frame:'), '54.0.38'));
  assert.throws(() => migrateAppDelegate(migrateAppDelegate(original, '54.0.38').replace('sceneDidBecomeActive', 'tamperedSceneDidBecomeActive'), '54.0.38'));
});

// Exercise the real Expo plist parser, including its null-prototype dictionaries.
test('prebuild accepts its own parsed scene manifest and rejects conflicting values', () => {
  const plist = require('@expo/plist').default;
  const parsed = plist.parse(plist.build({ UIApplicationSceneManifest: sceneManifest() })).UIApplicationSceneManifest;
  assert.equal(Object.getPrototypeOf(parsed), null);
  assert.deepEqual(checkedSceneManifest(parsed), sceneManifest());
  parsed.UIApplicationSupportsMultipleScenes = true;
  assert.throws(() => checkedSceneManifest(parsed));
  assert.throws(() => checkedSceneManifest({ ...sceneManifest(), UnknownCapability: true }));
});
