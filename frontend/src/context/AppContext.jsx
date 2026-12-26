import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../services/api.js";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("twiggy_token") || "");
  const [profile, setProfile] = useState(null);
  const [health, setHealth] = useState(null);
  const [cart, setCart] = useState({ items: [], item_count: 0, subtotal: 0, delivery_fee: 0, total_amount: 0 });
  const [orders, setOrders] = useState([]);
  const [preview, setPreview] = useState(null);
  const [toast, setToast] = useState(null);
  const [confirmSignOutOpen, setConfirmSignOutOpen] = useState(false);

  const showToast = useCallback((message, type = "info") => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 4000);
  }, []);

  const refreshHealth = useCallback(async () => {
    try {
      const h = await api.health();
      setHealth(h);
    } catch {
      setHealth({ status: "offline", dataset_loaded: false });
    }
  }, []);

  const refreshCart = useCallback(
    async (tok = token) => {
      if (!tok) return;
      try {
        const c = await api.getCart(tok);
        setCart(c);
      } catch {
        // ignore if token invalid
      }
    },
    [token]
  );

  const refreshOrders = useCallback(
    async (tok = token) => {
      if (!tok) return;
      try {
        const list = await api.listOrders(tok);
        setOrders(list);
      } catch {
        // ignore
      }
    },
    [token]
  );

  const applyAuthSession = useCallback(
    async (newToken, userObj) => {
      localStorage.setItem("twiggy_token", newToken);
      setToken(newToken);
      const me = userObj || (await api.getMe(newToken));
      setProfile(me);
      setPreview(null);
      await Promise.all([refreshCart(newToken), refreshOrders(newToken)]);
      return me;
    },
    [refreshCart, refreshOrders]
  );

  const signupSession = useCallback(
    async (payload) => {
      const { token: newToken, user } = await api.signup(payload);
      const me = await applyAuthSession(newToken, user);
      showToast(`Signed up as ${me.name} (${me.diet})`, "success");
      return me;
    },
    [applyAuthSession, showToast]
  );

  const loginSession = useCallback(
    async (payload) => {
      const { token: newToken, user } = await api.login(payload);
      const me = await applyAuthSession(newToken, user);
      showToast(`Logged in as ${me.name} (${me.diet})`, "success");
      return me;
    },
    [applyAuthSession, showToast]
  );

  const updateProfileSession = useCallback(
    async (payload) => {
      const me = await api.updateMe(payload, token);
      setProfile(me);
      showToast(`Profile updated (${me.diet})`, "success");
      return me;
    },
    [token, showToast]
  );

  const signOutSession = useCallback(async () => {
    localStorage.removeItem("twiggy_token");
    setPreview(null);
    setCart({ items: [], item_count: 0, subtotal: 0, delivery_fee: 0, total_amount: 0 });
    setOrders([]);
    try {
      const { token: guestToken } = await api.createEvalToken({
        diet: "veg",
        allergens: [],
        city: null,
        budget: null,
        name: "Guest User",
      });
      localStorage.setItem("twiggy_token", guestToken);
      setToken(guestToken);
      const me = await api.getMe(guestToken);
      setProfile(me);
    } catch {
      setToken("");
      setProfile(null);
    }
    showToast("Signed out successfully", "info");
  }, [showToast]);

  const initSession = useCallback(
    async (prefs = { diet: "veg", allergens: [], city: "", budget: 500, name: "Guest User" }) => {
      const payload = {
        diet: prefs.diet || "veg",
        allergens: Array.isArray(prefs.allergens)
          ? prefs.allergens
          : String(prefs.allergens || "")
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
        city: prefs.city || null,
        budget: prefs.budget ? Number(prefs.budget) : null,
        name: prefs.name || "Guest User",
      };
      const { token: newToken } = await api.createEvalToken(payload);
      localStorage.setItem("twiggy_token", newToken);
      setToken(newToken);
      const me = await api.getMe(newToken);
      setProfile(me);
      setPreview(null);
      await Promise.all([refreshCart(newToken), refreshOrders(newToken)]);
      showToast(`Profile updated (${me.diet})`, "success");
      return newToken;
    },
    [refreshCart, refreshOrders, showToast]
  );

  useEffect(() => {
    refreshHealth();
    (async () => {
      if (token) {
        try {
          const me = await api.getMe(token);
          setProfile(me);
          await Promise.all([refreshCart(token), refreshOrders(token)]);
          return;
        } catch {
          localStorage.removeItem("twiggy_token");
        }
      }
      try {
        await initSession({ diet: "veg", allergens: [], city: "", budget: null, name: "Guest User" });
      } catch {
        // backend may still be starting
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <AppContext.Provider
      value={{
        token,
        profile,
        health,
        cart,
        orders,
        preview,
        toast,
        setPreview,
        showToast,
        initSession,
        signupSession,
        loginSession,
        updateProfileSession,
        signOutSession,
        confirmSignOutOpen,
        setConfirmSignOutOpen,
        requestSignOut: () => setConfirmSignOutOpen(true),
        refreshCart,
        refreshOrders,
        refreshHealth,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  return useContext(AppContext);
}
