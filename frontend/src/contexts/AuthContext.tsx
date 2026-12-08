import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import {
  createUserWithEmailAndPassword,
  onAuthStateChanged,
  sendEmailVerification,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signOut,
  updateProfile,
  type User as FirebaseUser,
} from "firebase/auth";
import { api, setAuthTokenResolver } from "@/services/api";
import { auth, isFirebaseClientConfigured } from "@/services/firebase";
import { translate, type TranslationKey } from "@/i18n/translations";
import { getCookie, setCookie, deleteCookie } from "@/utils/cookies";
import type { ServerSettings, UserProfile } from "@/types";

interface HealthInfo {
  llm_configured: boolean;
  llm_provider: string;
  llm_model: string;
  firebase_configured: boolean;
  dev_auth_bypass: boolean;
}

interface AuthContextValue {
  firebaseUser: FirebaseUser | null;
  profile: UserProfile | null;
  serverSettings: ServerSettings | null;
  health: HealthInfo | null;
  loading: boolean;
  isAuthenticated: boolean;
  devSessionEmail: string | null;
  theme: "light" | "dark";
  language: string;
  t: (key: TranslationKey) => string;
  toggleTheme: () => void;
  setLanguage: (lang: string) => void;
  loginWithEmail: (email: string, password: string) => Promise<void>;
  registerWithEmail: (email: string, password: string, displayName: string) => Promise<void>;
  resendVerificationEmail: (email: string, password: string) => Promise<void>;
  loginDevBypass: (email: string) => Promise<void>;
  resetPassword: (email: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue>({} as AuthContextValue);

const DEV_SESSION_KEY = "fp_dev_session_email";

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [firebaseUser, setFirebaseUser] = useState<FirebaseUser | null>(null);
  const [devSessionEmail, setDevSessionEmail] = useState<string | null>(() =>
    localStorage.getItem(DEV_SESSION_KEY)
  );
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [serverSettings, setServerSettings] = useState<ServerSettings | null>(null);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const cookieTheme = getCookie("zyra_theme");
    if (cookieTheme === "dark" || cookieTheme === "light") return cookieTheme;
    return (localStorage.getItem("fp_theme") as "light" | "dark") || "light";
  });
  const [language, setLanguageState] = useState<string>(
    () => getCookie("zyra_lang") || localStorage.getItem("fp_lang") || "en"
  );

  const explicitAuthInFlightRef = useRef(false);
  const profileRef = useRef<UserProfile | null>(null);

  useEffect(() => {
    profileRef.current = profile;
  }, [profile]);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
    localStorage.setItem("fp_theme", theme);
    setCookie("zyra_theme", theme, 180);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => {
      const next = prev === "dark" ? "light" : "dark";
      if (profileRef.current) {
        api.put("/settings", { theme_preference: next }).catch(() => {});
      }
      return next;
    });
  }, []);

  const setLanguage = useCallback((lang: string) => {
    setLanguageState(lang);
    localStorage.setItem("fp_lang", lang);
    setCookie("zyra_lang", lang, 180);
    if (profileRef.current || auth?.currentUser || localStorage.getItem(DEV_SESSION_KEY)) {
      api.put("/settings", { preferred_language: lang }).catch(() => {});
    }
  }, []);

  const t = useCallback((key: TranslationKey) => translate(language, key), [language]);

  useEffect(() => {
    setAuthTokenResolver(async () => {
      if (auth?.currentUser) {
        return auth.currentUser.getIdToken();
      }
      const devEmail = localStorage.getItem(DEV_SESSION_KEY);
      if (devEmail) {
        const uid = devEmail.replace(/[^a-zA-Z0-9]/g, "_");
        return `dev-token:${uid}:${devEmail}`;
      }
      // Falls back seamlessly to the HttpOnly zyra_session cookie sent via withCredentials: true
      return null;
    });
  }, []);

  const establishCookieSession = useCallback(async (token: string) => {
    try {
      await api.post("/auth/session/cookie", {}, { headers: { Authorization: `Bearer ${token}` } });
    } catch {
      // Non-fatal if cookie endpoint isn't reachable
    }
  }, []);

  const fetchBackendUser = useCallback(async (explicitToken?: string, throwOnError = false) => {
    const token =
      explicitToken ||
      (auth?.currentUser ? await auth.currentUser.getIdToken() : null) ||
      (() => {
        const devEmail = localStorage.getItem(DEV_SESSION_KEY);
        if (!devEmail) return null;
        const uid = devEmail.replace(/[^a-zA-Z0-9]/g, "_");
        return `dev-token:${uid}:${devEmail}`;
      })();

    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : undefined;
      const meRes = await api.get<UserProfile>("/auth/me", headers ? { headers } : undefined);
      setProfile(meRes.data);
      if (meRes.data.preferred_language && !getCookie("zyra_lang") && !localStorage.getItem("fp_lang")) {
        setLanguageState(meRes.data.preferred_language);
      }
      const setRes = await api.get<ServerSettings>("/settings", headers ? { headers } : undefined);
      setServerSettings(setRes.data);
      if (token) {
        await establishCookieSession(token);
      }
    } catch (err) {
      setProfile(null);
      setServerSettings(null);
      if (throwOnError) {
        throw err;
      }
    }
  }, [establishCookieSession]);

  useEffect(() => {
    api
      .get<HealthInfo>("/health")
      .then((res) => setHealth(res.data))
      .catch(() => setHealth(null));
  }, []);

  // Boot auth once on mount — never re-runs when user switches tabs or local state updates
  useEffect(() => {
    let active = true;

    const bootstrapSession = async () => {
      if (!isFirebaseClientConfigured || !auth) {
        const devEmail = localStorage.getItem(DEV_SESSION_KEY);
        const token = devEmail
          ? `dev-token:${devEmail.replace(/[^a-zA-Z0-9]/g, "_")}:${devEmail}`
          : undefined;
        await fetchBackendUser(token);
        if (active) setLoading(false);
        return () => {};
      }

      const unsub = onAuthStateChanged(auth, async (user) => {
        if (!active) return;
        setFirebaseUser(user);
        if (explicitAuthInFlightRef.current) {
          setLoading(false);
          return;
        }
        if (user) {
          if (user.providerData.some((p) => p.providerId === "password") && !user.emailVerified) {
            setFirebaseUser(null);
            setProfile(null);
            setServerSettings(null);
          } else {
            const token = await user.getIdToken();
            await fetchBackendUser(token);
          }
        } else {
          // Try existing HttpOnly session cookie or dev-token before marking signed-out
          const devEmail = localStorage.getItem(DEV_SESSION_KEY);
          const fallbackToken = devEmail
            ? `dev-token:${devEmail.replace(/[^a-zA-Z0-9]/g, "_")}:${devEmail}`
            : undefined;
          await fetchBackendUser(fallbackToken);
        }
        if (active) setLoading(false);
      });
      return unsub;
    };

    let cleanup: (() => void) | undefined;
    bootstrapSession().then((fn) => {
      cleanup = fn;
    });

    return () => {
      active = false;
      cleanup?.();
    };
  }, [fetchBackendUser]);

  const loginWithEmail = async (email: string, password: string) => {
    if (!auth) throw new Error("Firebase web configuration is missing in frontend/.env.");
    await api.post("/auth/validate-email", { email: email.trim() });
    explicitAuthInFlightRef.current = true;
    try {
      const cred = await signInWithEmailAndPassword(auth, email.trim(), password);
      if (!cred.user.emailVerified) {
        await signOut(auth);
        const err = new Error("EMAIL_NOT_VERIFIED: Please verify your real email inbox using the verification link sent to you before signing in.");
        throw err;
      }
      const token = await cred.user.getIdToken(true);
      await fetchBackendUser(token, true);
    } finally {
      explicitAuthInFlightRef.current = false;
    }
  };

  const registerWithEmail = async (email: string, password: string, displayName: string) => {
    if (!auth) throw new Error("Firebase web configuration is missing in frontend/.env.");
    const cleanEmail = email.trim();
    await api.post("/auth/validate-email", { email: cleanEmail });
    explicitAuthInFlightRef.current = true;
    try {
      const cred = await createUserWithEmailAndPassword(auth, cleanEmail, password);
      if (displayName.trim()) {
        await updateProfile(cred.user, { displayName: displayName.trim() });
      }
      await sendEmailVerification(cred.user);
      await signOut(auth);
    } finally {
      explicitAuthInFlightRef.current = false;
    }
  };

  const resendVerificationEmail = async (email: string, password: string) => {
    if (!auth) throw new Error("Firebase web configuration is missing in frontend/.env.");
    explicitAuthInFlightRef.current = true;
    try {
      const cred = await signInWithEmailAndPassword(auth, email.trim(), password);
      await sendEmailVerification(cred.user);
      await signOut(auth);
    } finally {
      explicitAuthInFlightRef.current = false;
    }
  };

  const loginDevBypass = async (email: string) => {
    const clean = email.trim();
    localStorage.setItem(DEV_SESSION_KEY, clean);
    setDevSessionEmail(clean);
    const uid = clean.replace(/[^a-zA-Z0-9]/g, "_");
    await fetchBackendUser(`dev-token:${uid}:${clean}`, true);
  };

  const resetPassword = async (email: string) => {
    if (!auth) throw new Error("Firebase web configuration is missing in frontend/.env.");
    await sendPasswordResetEmail(auth, email);
  };

  const logout = async () => {
    localStorage.removeItem(DEV_SESSION_KEY);
    deleteCookie("zyra_lang");
    setDevSessionEmail(null);
    setProfile(null);
    setServerSettings(null);
    try {
      await api.post("/auth/session/logout");
    } catch {
      // ignore cookie clear error
    }
    if (auth) {
      await signOut(auth);
    }
  };

  const isAuthenticated = Boolean(profile || (firebaseUser && profile) || (devSessionEmail && profile));

  return (
    <AuthContext.Provider
      value={{
        firebaseUser,
        profile,
        serverSettings,
        health,
        loading,
        isAuthenticated,
        devSessionEmail,
        theme,
        language,
        t,
        toggleTheme,
        setLanguage,
        loginWithEmail,
        registerWithEmail,
        resendVerificationEmail,
        loginDevBypass,
        resetPassword,
        logout,
        refreshProfile: () => fetchBackendUser(),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  return useContext(AuthContext);
}
