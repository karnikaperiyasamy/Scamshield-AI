import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  authApi,
  clearAuthSession,
  tryRefreshSession,
} from '../services/apiClient';
import type {
  AuthResponse,
  GuestLocalScan,
  MessageAnalysisResponse,
  MessageInputPayload,
  UserProfile,
} from '../types/api';

const PENDING_SAVE_STORAGE_KEY = 'scamshield_pending_guest_save';
const GUEST_HISTORY_STORAGE_KEY = 'scamshield_guest_local_scans';

export interface PendingGuestAnalysis {
  input: MessageInputPayload;
  report: MessageAnalysisResponse;
}

interface AuthContextValue {
  user: UserProfile | null;
  isInitializing: boolean;
  isAuthenticated: boolean;
  justLoggedOut: boolean;
  pendingGuestAnalysis: PendingGuestAnalysis | null;
  guestLocalScans: GuestLocalScan[];
  login: (email: string, password: string, rememberMe: boolean) => Promise<AuthResponse>;
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    confirm_password: string;
    accept_terms: boolean;
  }) => Promise<AuthResponse>;
  logout: () => Promise<void>;
  refreshUserProfile: () => Promise<void>;
  setUser: React.Dispatch<React.SetStateAction<UserProfile | null>>;
  preserveGuestAnalysisForAuth: (pending: PendingGuestAnalysis) => void;
  clearPendingGuestAnalysis: () => void;
  addGuestLocalScan: (input: MessageInputPayload, report: MessageAnalysisResponse) => void;
  clearGuestLocalScans: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function readSessionJson<T>(key: string, fallback: T): T {
  try {
    const raw = sessionStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [isInitializing, setIsInitializing] = useState(true);
  const [justLoggedOut, setJustLoggedOut] = useState(false);
  const [pendingGuestAnalysis, setPendingGuestAnalysis] = useState<PendingGuestAnalysis | null>(() =>
    readSessionJson<PendingGuestAnalysis | null>(PENDING_SAVE_STORAGE_KEY, null)
  );
  const [guestLocalScans, setGuestLocalScans] = useState<GuestLocalScan[]>(() =>
    readSessionJson<GuestLocalScan[]>(GUEST_HISTORY_STORAGE_KEY, [])
  );

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const refreshed = await tryRefreshSession();
        if (active && refreshed) {
          setUser(refreshed.user);
        }
      } catch {
        clearAuthSession();
      } finally {
        if (active) {
          setIsInitializing(false);
        }
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email: string, password: string, rememberMe: boolean) => {
    setJustLoggedOut(false);
    const res = await authApi.login({ email, password, remember_me: rememberMe });
    setUser(res.user);
    return res;
  }, []);

  const register = useCallback(
    async (payload: {
      full_name: string;
      email: string;
      password: string;
      confirm_password: string;
      accept_terms: boolean;
    }) => {
      setJustLoggedOut(false);
      const res = await authApi.register(payload);
      setUser(res.user);
      return res;
    },
    []
  );

  const logout = useCallback(async () => {
    setJustLoggedOut(true);
    await authApi.logout();
    setUser(null);
  }, []);

  const refreshUserProfile = useCallback(async () => {
    const profile = await authApi.me();
    setUser(profile);
  }, []);

  const preserveGuestAnalysisForAuth = useCallback((pending: PendingGuestAnalysis) => {
    setPendingGuestAnalysis(pending);
    try {
      sessionStorage.setItem(PENDING_SAVE_STORAGE_KEY, JSON.stringify(pending));
    } catch {
      // Ignore storage quota issues
    }
  }, []);

  const clearPendingGuestAnalysis = useCallback(() => {
    setPendingGuestAnalysis(null);
    try {
      sessionStorage.removeItem(PENDING_SAVE_STORAGE_KEY);
    } catch {
      // Ignore storage errors
    }
  }, []);

  const addGuestLocalScan = useCallback(
    (input: MessageInputPayload, report: MessageAnalysisResponse) => {
      setGuestLocalScans((prev) => {
        const next: GuestLocalScan[] = [
          {
            id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()),
            input,
            report,
            created_at: new Date().toISOString(),
          },
          ...prev,
        ].slice(0, 10);
        try {
          sessionStorage.setItem(GUEST_HISTORY_STORAGE_KEY, JSON.stringify(next));
        } catch {
          // Ignore quota errors
        }
        return next;
      });
    },
    []
  );

  const clearGuestLocalScans = useCallback(() => {
    setGuestLocalScans([]);
    try {
      sessionStorage.removeItem(GUEST_HISTORY_STORAGE_KEY);
    } catch {
      // Ignore
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isInitializing,
        isAuthenticated: Boolean(user),
        justLoggedOut,
        pendingGuestAnalysis,
        guestLocalScans,
        login,
        register,
        logout,
        refreshUserProfile,
        setUser,
        preserveGuestAnalysisForAuth,
        clearPendingGuestAnalysis,
        addGuestLocalScan,
        clearGuestLocalScans,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
