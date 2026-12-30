import { createContext, useContext, useEffect, useState } from 'react';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    try {
      const raw = localStorage.getItem('cem_auth');
      if (raw) {
        const parsed = JSON.parse(raw);
        setUser(parsed.user || null);
        setToken(parsed.token || null);
      }
    } catch (_) {
      localStorage.removeItem('cem_auth');
    } finally {
      setLoading(false);
    }
    const handleUnauthorized = () => {
      setUser(null);
      setToken(null);
    };
    window.addEventListener('cem:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('cem:unauthorized', handleUnauthorized);
  }, []);

  const login = (userData, tokenValue) => {
    setUser(userData);
    setToken(tokenValue);
    localStorage.setItem('cem_auth', JSON.stringify({ user: userData, token: tokenValue }));
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('cem_auth');
  };

  const updateUser = (patch) => {
    setUser((prev) => {
      const next = { ...(prev || {}), ...patch };
      localStorage.setItem('cem_auth', JSON.stringify({ user: next, token }));
      return next;
    });
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, logout, updateUser, isAdmin: user?.role === 'admin', isStudent: user?.role === 'student' }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
