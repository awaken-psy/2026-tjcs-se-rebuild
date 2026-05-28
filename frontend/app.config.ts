import { ExpoConfig, ConfigContext } from 'expo/config';
import { load } from '@expo/env';

// Load .env file
load(__dirname);

export default ({ config }: ConfigContext): ExpoConfig => ({
  ...config,
  name: 'Time Capsule',
  slug: 'time-capsule',
  version: '1.0.0',
  orientation: 'portrait',
  icon: './assets/images/icon.png',
  scheme: 'timecapsule',
  userInterfaceStyle: 'automatic',
  newArchEnabled: true,
  splash: {
    image: './assets/images/splash-icon.png',
    resizeMode: 'contain',
    backgroundColor: '#ffffff',
  },
  ios: {
    supportsTablet: true,
    bundleIdentifier: 'com.timecapsule.app',
    infoPlist: {
      NSLocationWhenInUseUsageDescription: 'This app needs access to your location to create capsules at your current position.',
      NSLocationAlwaysAndWhenInUseUsageDescription: 'This app needs access to your location to create capsules at your current position.',
    },
  },
  android: {
    adaptiveIcon: {
      foregroundImage: './assets/images/adaptive-icon.png',
      backgroundColor: '#ffffff',
    },
    edgeToEdgeEnabled: true,
    predictiveBackGestureEnabled: false,
    package: 'com.timecapsule.app',
    permissions: [
      'ACCESS_FINE_LOCATION',
      'ACCESS_COARSE_LOCATION',
    ],
  },
  web: {
    bundler: 'metro',
    output: 'static',
    favicon: './assets/images/favicon.png',
  },
  plugins: ['expo-router', 'expo-secure-store', 'expo-image-picker'],
  experiments: {
    typedRoutes: true,
  },
  extra: {
    apiUrl: process.env.EXPO_PUBLIC_API_URL,
    gaodeAndroidKey: process.env.EXPO_PUBLIC_GAODE_ANDROID_KEY,
    gaodeIosKey: process.env.EXPO_PUBLIC_GAODE_IOS_KEY,
  },
});
