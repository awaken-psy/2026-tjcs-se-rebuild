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
    // Skip if still loading OR not yet mounted
    if (isLoading || !isMountedRef.current) {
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
    if (targetNav && targetNav !== lastNavRef.current) {
      lastNavRef.current = targetNav;
      // Use router.push instead of router.replace for better Android compatibility
      // Direct call without setTimeout to avoid timing issues
      router.push(targetNav as any);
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
        </Stack>
      </ThemeProvider>
    </PaperProvider>
  );
}
