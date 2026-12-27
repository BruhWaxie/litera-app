import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { getMe, logoutUser } from "../api/auth.js";

const DRAFT_KEY = "litera_reg_draft";

const EMPTY_DRAFT = {
  role: "STUDENT",
  first_name: "",
  last_name: "",
  patronymic: "",
  email: "",
  password: "", // Never written to sessionStorage
};

function loadSafeDraft() {
  try {
    const raw = sessionStorage.getItem(DRAFT_KEY);
    if (!raw) return EMPTY_DRAFT;
    const parsed = JSON.parse(raw);
    return { ...EMPTY_DRAFT, ...parsed, password: "" };
  } catch {
    return EMPTY_DRAFT;
  }
}

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [regDraft, setRegDraftState] = useState(loadSafeDraft);
  const [regFieldErrors, setRegFieldErrors] = useState({});

  const refreshMe = useCallback(async () => {
    try {
      const data = await getMe();
      setUser(data.user);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshMe();
  }, [refreshMe]);

  const setRegDraft = useCallback((updater) => {
    setRegDraftState((prev) => {
      const next = typeof updater === "function" ? updater(prev) : updater;
      try {
        const { password, ...safeFields } = next;
        sessionStorage.setItem(DRAFT_KEY, JSON.stringify(safeFields));
      } catch {
        // Ignore storage errors
      }
      return next;
    });
  }, []);

  const clearRegDraft = useCallback(() => {
    setRegDraftState(EMPTY_DRAFT);
    setRegFieldErrors({});
    try {
      sessionStorage.removeItem(DRAFT_KEY);
    } catch {
      // Ignore storage errors
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      await logoutUser();
    } finally {
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        setUser,
        refreshMe,
        logout,
        regDraft,
        setRegDraft,
        clearRegDraft,
        regFieldErrors,
        setRegFieldErrors,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
