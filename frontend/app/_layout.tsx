import FontAwesome from '@expo/vector-icons/FontAwesome';
import { DarkTheme, DefaultTheme, ThemeProvider } from '@react-navigation/native';
import { useFonts } from 'expo-font';
import { Stack, useRouter, useSegments } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { useEffect, useRef } from 'react';
import 'react-native-reanimated';
import { PaperProvider } from 'react-native-paper';

import { useColorScheme } from '@/components/useColorScheme';
import { useAuth } from '../src/hooks/useAuth';
import { initializeGlobalErrorHandler } from '@/src/utils/logger';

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
    // Only navigate after loading is complete
    if (isLoading) {
      return;
    }

    const inAuthGroup = segments[0] === '(auth)';

    // Determine target navigation
    let targetNav: string | null = null;
    if (!isAuthenticated && !inAuthGroup) {
      targetNav = '/(auth)/login';
    } else if (isAuthenticated && inAuthGroup) {
      targetNav = '/';
    }

    // Only navigate if we have a target and it's different from last navigation
    // Also wait for component to be mounted to avoid navigation during initial render
    if (targetNav && targetNav !== lastNavRef.current) {
      // Small delay to ensure router is ready
      setTimeout(() => {
        if (isMountedRef.current && targetNav !== lastNavRef.current) {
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
              title: '创建胶囊',
              headerBackVisible: true,
              headerTintColor: '#333',
              headerTitleStyle: {
                color: '#333',
              },
            }}
          />
          <Stack.Screen
            name="capsule-stats"
            options={{
              headerShown: true,
              title: 'Statistics',
              headerBackVisible: true,
              headerTintColor: '#333',
              headerTitleStyle: {
                color: '#333',
              },
            }}
          />
          <Stack.Screen
            name="capsule/[id]"
            options={{
              headerShown: true,
              title: '胶囊详情',
              headerBackVisible: true,
              headerTintColor: '#333',
              headerTitleStyle: {
                color: '#333',
                fontWeight: '600',
              },
            }}
          />
        </Stack>
      </ThemeProvider>
    </PaperProvider>
  );
}
