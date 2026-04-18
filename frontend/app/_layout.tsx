import FontAwesome from '@expo/vector-icons/FontAwesome';
import { DarkTheme, DefaultTheme, ThemeProvider } from '@react-navigation/native';
import { useFonts } from 'expo-font';
import { Stack, useRouter, useSegments } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import Constants from 'expo-constants';
import { useEffect, useRef } from 'react';
import 'react-native-reanimated';
import { BackHandler, Platform, Alert } from 'react-native';
import { PaperProvider } from 'react-native-paper';

import { useColorScheme } from '@/components/useColorScheme';
import { useAuth } from '../src/hooks/useAuth';
import { initializeGlobalErrorHandler } from '@/src/utils/logger';

// Initialize AMap Geolocation SDK (only on native platforms)
if (Platform.OS !== 'web') {
  const { init } = require('react-native-amap-geolocation');
  const gaodeAndroidKey = Constants.expoConfig?.extra?.gaodeAndroidKey || '';
  const gaodeIosKey = Constants.expoConfig?.extra?.gaodeIosKey || '';

  if ((Platform.OS === 'android' && gaodeAndroidKey) ||
      (Platform.OS === 'ios' && gaodeIosKey)) {
    init({
      android: gaodeAndroidKey,
      ios: gaodeIosKey,
    }).then(() => {
      console.log('[AMapGeolocation] SDK initialized successfully');
    }).catch((err: Error) => {
      console.error('[AMapGeolocation] Failed to initialize:', err);
    });
  }
}

// Debug logging for navigation issues
const DEBUG_NAV = true;
const navLog = (message: string, data?: any) => {
  if (DEBUG_NAV) {
    console.log(`[NAV_DEBUG] ${message}`, data !== undefined ? data : '');
  }
};

export {
  // Catch any errors thrown by the Layout component.
  ErrorBoundary,
} from 'expo-router';

// Prevent the splash screen from auto-hiding before asset loading is complete.
SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const [loaded, error] = useFonts({
    SpaceMono: require('../assets/fonts/SpaceMono-Regular.ttf'),
    ...FontAwesome.font,
  });

  // Expo Router uses Error Boundaries to catch errors in the navigation tree.
  useEffect(() => {
    if (error) throw error;
  }, [error]);

  useEffect(() => {
    if (loaded) {
      SplashScreen.hideAsync();
    }
  }, [loaded]);

  if (!loaded) {
    return null;
  }

  return <RootLayoutNav />;
}

function RootLayoutNav() {
  const colorScheme = useColorScheme();
  const { isLoading, isAuthenticated, initialize } = useAuth();
  const segments = useSegments();
  const router = useRouter();

  // Track last navigation to prevent redundant redirects
  const lastNavRef = useRef<string | null>(null);
  // Track if component is mounted and ready for navigation
  const isMountedRef = useRef(false);

  useEffect(() => {
    // 初始化全局错误处理器
    initializeGlobalErrorHandler();
    // 初始化认证
    initialize();
  }, []);

  // Handle Android hardware back button at root level
  // This is the correct fix for Expo Router's known issue where
  // the back button exits the app instead of navigating back
  useEffect(() => {
    if (Platform.OS !== 'android') return;

    const backHandler = BackHandler.addEventListener('hardwareBackPress', () => {
      navLog('[RootLayout] Android back button pressed', { segments });

      // Check current route
      const currentSegment = segments[0];
      const inAuthGroup = currentSegment === '(auth)';
      const inTabsGroup = currentSegment === '(tabs)';
      const isNestedScreen = currentSegment === 'create-capsule' ||
                             currentSegment === 'modal' ||
                             currentSegment?.startsWith('(') === false;

      // If we're on a nested screen (not tabs, not auth), we can go back
      if (isNestedScreen && !inAuthGroup) {
        navLog('[RootLayout] Navigating back from nested screen');
        router.back();
        return true; // Prevent default behavior
      }

      // If we're on tabs, prevent exit (or show confirmation)
      if (inTabsGroup) {
        navLog('[RootLayout] On tab screen, preventing exit');
        return true; // Prevent default behavior (exit)
      }

      // For auth screens, allow default behavior
      navLog('[RootLayout] Allowing default back behavior');
      return false;
    });

    return () => {
      navLog('[RootLayout] Removing back handler');
      backHandler.remove();
    };
  }, [segments, router]);

  // Mark component as mounted after initial render
  useEffect(() => {
    // Use InteractionManager to wait for initial interactions to complete
    const timer = setTimeout(() => {
      isMountedRef.current = true;
    }, 100); // Small delay to ensure router is ready

    return () => clearTimeout(timer);
  }, []);

  // Handle auth-based navigation redirects
  useEffect(() => {
    navLog('[Auth Redirect] Effect triggered', {
      isLoading,
      isAuthenticated,
      segments,
      lastNav: lastNavRef.current,
      isMounted: isMountedRef.current
    });

    // Only navigate after loading is complete
    if (isLoading) {
      navLog('[Auth Redirect] Still loading, skipping');
      return;
    }

    const inAuthGroup = segments[0] === '(auth)';
    const inCreateCapsule = segments.includes('create-capsule');

    navLog('[Auth Redirect] Route analysis', {
      inAuthGroup,
      inCreateCapsule
    });

    // Don't redirect if user is on create-capsule page
    if (inCreateCapsule) {
      navLog('[Auth Redirect] On create-capsule, skipping redirect');
      return;
    }

    // Determine target navigation
    let targetNav: string | null = null;
    if (!isAuthenticated && !inAuthGroup) {
      targetNav = '/(auth)/login';
    } else if (isAuthenticated && inAuthGroup) {
      targetNav = '/';
    }

    navLog('[Auth Redirect] Target navigation', { targetNav, lastNav: lastNavRef.current });

    // Only navigate if we have a target and it's different from last navigation
    // Also wait for component to be mounted to avoid navigation during initial render
    if (targetNav && targetNav !== lastNavRef.current) {
      navLog('[Auth Redirect] Will navigate to', targetNav);
      // Small delay to ensure router is ready
      setTimeout(() => {
        if (isMountedRef.current && targetNav !== lastNavRef.current) {
          navLog('[Auth Redirect] Executing router.replace to', targetNav);
          lastNavRef.current = targetNav;
          router.replace(targetNav as any);
        }
      }, 50);
    }
  }, [isAuthenticated, isLoading, segments]);

  if (isLoading) {
    return null; // Or a loading screen
  }

  return (
    <PaperProvider>
      <ThemeProvider value={colorScheme === 'dark' ? DarkTheme : DefaultTheme}>
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Screen name="(auth)" options={{ headerShown: false, headerBackVisible: false }} />
          <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
          <Stack.Screen
            name="create-capsule"
            options={{
              headerShown: true,
              title: 'Create Capsule',
              headerBackVisible: true,
              gestureEnabled: true,
              animation: 'slide_from_bottom',
              headerBackTitleVisible: false,
              headerTintColor: Platform.OS === 'android' ? '#2f95dc' : undefined,
            }}
          />
        </Stack>
      </ThemeProvider>
    </PaperProvider>
  );
}
