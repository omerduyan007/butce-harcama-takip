import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  fetchCurrentUser,
  loginRequest,
  registerRequest,
  updatePreferences,
} from '../api/auth';
import {
  getStoredToken,
  setStoredToken,
  setUnauthorizedHandler,
} from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken());
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => Boolean(getStoredToken()));

  const logout = useCallback(() => {
    setStoredToken(null);
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(logout);
    return () => setUnauthorizedHandler(null);
  }, [logout]);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }

    let cancelled = false;
    setLoading(true);
    fetchCurrentUser()
      .then((profile) => {
        if (!cancelled) {
          setUser(profile);
        }
      })
      .catch(() => {
        if (!cancelled) {
          logout();
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [token, logout]);

  const login = async (email, password) => {
    const data = await loginRequest({ email, password });
    setStoredToken(data.access_token);
    setToken(data.access_token);
    const profile = await fetchCurrentUser();
    setUser(profile);
    return profile;
  };

  const register = async (email, password, fullName) => {
    await registerRequest({
      email,
      password,
      full_name: fullName,
    });
    return login(email, password);
  };

  const toggleAiEnabled = async (nextValue) => {
    const updated = await updatePreferences({ ai_enabled: nextValue });
    setUser(updated);
    return updated;
  };

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        loading,
        isAuthenticated: Boolean(token),
        login,
        register,
        logout,
        toggleAiEnabled,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth yalnızca AuthProvider içinde kullanılabilir.');
  }
  return ctx;
}
