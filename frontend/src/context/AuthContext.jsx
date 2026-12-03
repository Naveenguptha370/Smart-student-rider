import React, { createContext, useContext, useEffect, useState } from 'react';
import api from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('campusmove_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('campusmove_token');
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get('/api/auth/me')
      .then((res) => {
        setUser(res.data);
        localStorage.setItem('campusmove_user', JSON.stringify(res.data));
      })
      .catch(() => {
        localStorage.removeItem('campusmove_token');
        localStorage.removeItem('campusmove_user');
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password) => {
    const res = await api.post('/api/auth/login', { email, password });
    localStorage.setItem('campusmove_token', res.data.access_token);
    localStorage.setItem('campusmove_user', JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload) => {
    const res = await api.post('/api/auth/register', payload);
    localStorage.setItem('campusmove_token', res.data.access_token);
    localStorage.setItem('campusmove_user', JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = () => {
    localStorage.removeItem('campusmove_token');
    localStorage.removeItem('campusmove_user');
    setUser(null);
  };

  const refreshUser = async () => {
    const res = await api.get('/api/auth/me');
    setUser(res.data);
    localStorage.setItem('campusmove_user', JSON.stringify(res.data));
    return res.data;
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
