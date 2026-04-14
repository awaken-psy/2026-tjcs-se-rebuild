import { useAuthStore } from '../stores/authStore';

export function useAuth() {
  const { user, isLoading, isAuthenticated, initialize, setUser, logout } = useAuthStore();
  return { user, isLoading, isAuthenticated, initialize, setUser, logout };
}
