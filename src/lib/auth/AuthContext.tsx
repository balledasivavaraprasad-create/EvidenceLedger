import { useQueryClient } from "@tanstack/react-query";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { authApi } from "@/lib/api/auth";
import { ApiClientError, registerSessionExpiredHandler } from "@/lib/api/client";
import type { UserPublic } from "@/lib/api/contracts";

export type AuthStatus = "loading" | "authenticated" | "unauthenticated";

export interface PendingMfaChallenge {
  challengeToken: string;
  identifier?: string;
}

export interface AuthContextValue {
  status: AuthStatus;
  user: UserPublic | null;
  pendingMfaChallenge: PendingMfaChallenge | null;
  sessionExpiredNotice: string | null;
  clearSessionNotice: () => void;
  refreshUser: () => Promise<UserPublic | null>;
  setAuthenticatedUser: (user: UserPublic) => void;
  setPendingMfa: (challengeToken: string, identifier?: string) => void;
  login: (
    identifier: string,
    password: string,
  ) => Promise<{ mfaRequired: boolean; user: UserPublic | null }>;
  completeMfa: (code: string, challengeTokenOverride?: string) => Promise<UserPublic>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export interface AuthProviderProps {
  children: ReactNode;
  initialUser?: UserPublic | null;
}

export function AuthProvider({ children, initialUser }: AuthProviderProps) {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<AuthStatus>(
    initialUser ? "authenticated" : initialUser === null ? "unauthenticated" : "loading",
  );
  const [user, setUser] = useState<UserPublic | null>(initialUser ?? null);
  const [pendingMfaChallenge, setPendingMfaChallenge] = useState<PendingMfaChallenge | null>(null);
  const [sessionExpiredNotice, setSessionExpiredNotice] = useState<string | null>(null);
  const wasAuthenticatedRef = useRef<boolean>(Boolean(initialUser));

  useEffect(() => {
    wasAuthenticatedRef.current = status === "authenticated";
  }, [status]);

  useEffect(() => {
    registerSessionExpiredHandler(() => {
      if (wasAuthenticatedRef.current) {
        setSessionExpiredNotice("Your session expired. Sign in again to continue.");
      }
      setUser(null);
      setPendingMfaChallenge(null);
      setStatus("unauthenticated");
      queryClient.clear();
    });
    return () => registerSessionExpiredHandler(null);
  }, [queryClient]);

  const refreshUser = useCallback(async (): Promise<UserPublic | null> => {
    try {
      const profile = await authApi.getMe();
      setUser(profile);
      setStatus("authenticated");
      setSessionExpiredNotice(null);
      return profile;
    } catch (err) {
      if (err instanceof ApiClientError && (err.status === 401 || err.status === 403)) {
        setUser(null);
        setStatus("unauthenticated");
        return null;
      }
      setUser(null);
      setStatus("unauthenticated");
      return null;
    }
  }, []);

  useEffect(() => {
    if (initialUser !== undefined) return;
    // The callback establishes the session. A late anonymous /me or refresh
    // response could otherwise clear the newly authenticated user.
    if (window.location.pathname === "/auth/oauth/callback") {
      setStatus("unauthenticated");
      return;
    }
    const controller = new AbortController();
    void (async () => {
      try {
        const profile = await authApi.getMe(controller.signal);
        if (!controller.signal.aborted) {
          setUser(profile);
          setStatus("authenticated");
        }
      } catch {
        if (!controller.signal.aborted) {
          setUser(null);
          setStatus("unauthenticated");
        }
      }
    })();
    return () => controller.abort();
  }, [initialUser]);

  const setAuthenticatedUser = useCallback((nextUser: UserPublic) => {
    setPendingMfaChallenge(null);
    setSessionExpiredNotice(null);
    setUser(nextUser);
    setStatus("authenticated");
  }, []);

  const setPendingMfa = useCallback((challengeToken: string, identifier?: string) => {
    setPendingMfaChallenge({ challengeToken, identifier });
    setUser(null);
    setStatus("unauthenticated");
  }, []);

  const clearSessionNotice = useCallback(() => {
    setSessionExpiredNotice(null);
  }, []);

  const login = useCallback(async (identifier: string, password: string) => {
    setSessionExpiredNotice(null);
    const res = await authApi.login(identifier, password);
    if (res.mfa_required) {
      if (!res.challenge_token) {
        throw new ApiClientError(500, "MFA challenge token missing from server response");
      }
      setPendingMfaChallenge({ challengeToken: res.challenge_token, identifier });
      setStatus("unauthenticated");
      return { mfaRequired: true, user: null };
    }
    const authenticatedUser = res.user ?? (await authApi.getMe());
    setPendingMfaChallenge(null);
    setUser(authenticatedUser);
    setStatus("authenticated");
    return { mfaRequired: false, user: authenticatedUser };
  }, []);

  const completeMfa = useCallback(
    async (code: string, challengeTokenOverride?: string): Promise<UserPublic> => {
      const token = challengeTokenOverride ?? pendingMfaChallenge?.challengeToken;
      if (!token) {
        throw new ApiClientError(400, "Your verification challenge expired. Sign in again.");
      }
      const res = await authApi.completeMfaChallenge(token, code);
      const authenticatedUser = res.user ?? (await authApi.getMe());
      setPendingMfaChallenge(null);
      setSessionExpiredNotice(null);
      setUser(authenticatedUser);
      setStatus("authenticated");
      return authenticatedUser;
    },
    [pendingMfaChallenge],
  );

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } finally {
      setUser(null);
      setPendingMfaChallenge(null);
      setSessionExpiredNotice(null);
      setStatus("unauthenticated");
      queryClient.clear();
    }
  }, [queryClient]);

  const logoutAll = useCallback(async () => {
    try {
      await authApi.logoutAll();
    } finally {
      setUser(null);
      setPendingMfaChallenge(null);
      setSessionExpiredNotice(null);
      setStatus("unauthenticated");
      queryClient.clear();
    }
  }, [queryClient]);

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user,
      pendingMfaChallenge,
      sessionExpiredNotice,
      clearSessionNotice,
      refreshUser,
      setAuthenticatedUser,
      setPendingMfa,
      login,
      completeMfa,
      logout,
      logoutAll,
    }),
    [
      status,
      user,
      pendingMfaChallenge,
      sessionExpiredNotice,
      clearSessionNotice,
      refreshUser,
      setAuthenticatedUser,
      setPendingMfa,
      login,
      completeMfa,
      logout,
      logoutAll,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside <AuthProvider>");
  }
  return ctx;
}

export function useOptionalAuth(): AuthContextValue | null {
  return useContext(AuthContext);
}
