import React, { createContext, useState, useEffect, useContext } from 'react';
import api from '../services/api';

interface User {
  email: string;
  role: string;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, role: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    // Check if token exists in localStorage on startup
    const storedToken = localStorage.getItem('cdis_token');
    const storedUserStr = localStorage.getItem('cdis_user');
    
    if (storedToken && storedUserStr) {
      setToken(storedToken);
      try {
        setUser(JSON.parse(storedUserStr));
      } catch (e) {
        localStorage.removeItem('cdis_user');
      }
    }
    setLoading(false);

    // Bind event for session expiration
    const handleExpired = () => {
      setUser(null);
      setToken(null);
    };

    window.addEventListener('auth_session_expired', handleExpired);
    return () => {
      window.removeEventListener('auth_session_expired', handleExpired);
    };
  }, []);

  const login = async (email: string, password: string) => {
    setLoading(true);
    try {
      const response = await api.post('/auth/login', { email, password });
      const { access_token, role } = response.data;
      
      localStorage.setItem('cdis_token', access_token);
      const userData = { email, role };
      localStorage.setItem('cdis_user', JSON.stringify(userData));
      
      setToken(access_token);
      setUser(userData);
    } finally {
      setLoading(false);
    }
  };

  const register = async (email: string, password: string, role: string) => {
    setLoading(true);
    try {
      await api.post('/auth/register', { email, password, role });
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem('cdis_token');
    localStorage.removeItem('cdis_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
