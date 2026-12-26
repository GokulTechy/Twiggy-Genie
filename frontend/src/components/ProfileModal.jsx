import React, { useEffect, useState } from "react";
import { X, ShieldCheck, LogIn, UserPlus, UserCog, MapPin, Wallet, Mail, Lock, User } from "lucide-react";
import { useApp } from "../context/AppContext.jsx";

const DIET_OPTIONS = [
  { id: "veg", label: "Veg", dot: "#15803D" },
  { id: "jain", label: "Jain", dot: "#047857" },
  { id: "eggetarian", label: "Egg", dot: "#D97706" },
  { id: "nonveg", label: "Non-Veg", dot: "#DC2626" },
];

const QUICK_ALLERGENS = ["peanut", "dairy", "gluten", "egg", "shellfish", "tree_nut"];

export function ProfileModal({ open, initialMode = "login", onClose }) {
  const { profile, initSession, signupSession, loginSession, updateProfileSession, requestSignOut, showToast } = useApp();
  const [mode, setMode] = useState(initialMode); // login | signup | profile
  const [name, setName] = useState(profile?.name || "");
  const [email, setEmail] = useState(profile?.email || "");
  const [password, setPassword] = useState("");
  const [address, setAddress] = useState(profile?.address || "");
  const [diet, setDiet] = useState(profile?.diet || "veg");
  const [allergens, setAllergens] = useState((profile?.allergens || []).join(", "));
  const [city, setCity] = useState(profile?.city || "");
  const [budget, setBudget] = useState(profile?.budget || "");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (open) {
      setMode(initialMode || "login");
      setError("");
      if (profile) {
        setName(profile.name || "");
        setAddress(profile.address || "");
        setDiet(profile.diet || "veg");
        setAllergens((profile.allergens || []).join(", "));
        setCity(profile.city || "");
        setBudget(profile.budget || "");
      }
    }
  }, [open, initialMode, profile]);

  if (!open) return null;

  const parseAllergens = () =>
    String(allergens || "")
      .split(",")
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean);

  const toggleAllergen = (item) => {
    const current = new Set(parseAllergens());
    if (current.has(item)) current.delete(item);
    else current.add(item);
    setAllergens(Array.from(current).join(", "));
  };

  const activeAllergenSet = new Set(parseAllergens());
  const avatarInitial = (profile?.name || "G").trim().charAt(0).toUpperCase();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      if (mode === "login") {
        await loginSession({ email, password });
      } else if (mode === "signup") {
        await signupSession({
          name: name || "Twiggy User",
          email,
          password,
          address: address || null,
          diet,
          allergens: parseAllergens(),
          city: city || null,
          budget: budget ? Number(budget) : null,
        });
      } else if (profile?.email) {
        await updateProfileSession({
          name: name || profile.name,
          address: address || null,
          diet,
          allergens: parseAllergens(),
          city: city || null,
          budget: budget ? Number(budget) : null,
        });
      } else {
        await initSession({ diet, allergens, city, budget, name: name || "Guest User" });
      }
      setPassword("");
      onClose();
    } catch (err) {
      setError(err.message || "Authentication failed.");
      showToast(err.message || "Authentication failed.", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#1F1B18]/60 p-4 backdrop-blur-sm">
      <div className="flex max-h-[92vh] w-full max-w-md flex-col overflow-hidden rounded-[1.75rem] border border-[#E8DFD2] bg-[#FAF7F2] shadow-2xl">
        {/* Espresso editorial header */}
        <div className="relative overflow-hidden bg-[#1F1B18] px-6 py-5 text-[#FAF7F2]">
          <div className="pointer-events-none absolute -right-10 -top-10 h-32 w-32 rounded-full bg-[#D94826]/30 blur-2xl" />
          <div className="relative z-10 flex items-center gap-3.5 pr-8">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#D94826] font-display text-xl font-bold text-white shadow-md">
              {avatarInitial}
            </div>
            <div className="min-w-0">
              <h2 className="font-display text-xl font-bold leading-tight tracking-tight">
                {mode === "login" ? "Welcome back" : mode === "signup" ? "Join Twiggy Genie" : "Your Taste Profile"}
              </h2>
              {profile?.email && (
                <p className="truncate text-[11px] text-[#CFC4B8]">
                  {profile.name} · {profile.email}
                </p>
              )}
            </div>
          </div>
          <button
            onClick={onClose}
            aria-label="Close modal"
            className="absolute right-4 top-4 z-20 rounded-full bg-white/10 p-1.5 text-[#FAF7F2] transition hover:bg-white/20"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="overflow-y-auto p-6">
          {/* Pill tab switcher */}
          <div className="grid grid-cols-3 gap-1 rounded-full border border-[#E8DFD2] bg-white p-1 text-xs font-semibold">
            {[
              { id: "login", label: "Log In", icon: LogIn },
              { id: "signup", label: "Sign Up", icon: UserPlus },
              { id: "profile", label: "Profile", icon: UserCog },
            ].map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => {
                    setMode(tab.id);
                    setError("");
                  }}
                  className={`inline-flex items-center justify-center gap-1.5 rounded-full py-1.5 transition ${
                    mode === tab.id ? "bg-[#1F1B18] text-[#FAF7F2] shadow-sm" : "text-[#6F655C] hover:text-[#1F1B18]"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {tab.label}
                </button>
              );
            })}
          </div>

          <p className="mt-3 flex items-center gap-1.5 rounded-xl border border-emerald-200/80 bg-emerald-50/70 px-3 py-2 text-[11px] font-medium text-emerald-900">
            <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-emerald-700" />
            Your cart, orders & food preferences stay private to your account.
          </p>

          {error && (
            <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-4 space-y-3.5">
            {mode !== "login" && (
              <div>
                <label htmlFor="auth-name" className="block text-[11px] font-bold uppercase tracking-wider text-[#6F655C]">
                  Name
                </label>
                <div className="relative mt-1">
                  <User className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                  <input
                    id="auth-name"
                    name="name"
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    required={mode === "signup"}
                    placeholder="e.g. Priya Sharma"
                    className="w-full rounded-xl border border-[#E8DFD2] bg-white py-2 pl-9 pr-3 text-sm text-[#1F1B18] focus:border-[#D94826] focus:outline-none"
                  />
                </div>
              </div>
            )}

            {(mode === "login" || mode === "signup") && (
              <>
                <div>
                  <label htmlFor="auth-email" className="block text-[11px] font-bold uppercase tracking-wider text-[#6F655C]">
                    Email
                  </label>
                  <div className="relative mt-1">
                    <Mail className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                    <input
                      id="auth-email"
                      name="email"
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      required
                      placeholder="you@example.com"
                      className="w-full rounded-xl border border-[#E8DFD2] bg-white py-2 pl-9 pr-3 text-sm text-[#1F1B18] focus:border-[#D94826] focus:outline-none"
                    />
                  </div>
                </div>
                <div>
                  <label htmlFor="auth-password" className="block text-[11px] font-bold uppercase tracking-wider text-[#6F655C]">
                    Password
                  </label>
                  <div className="relative mt-1">
                    <Lock className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                    <input
                      id="auth-password"
                      name="password"
                      type="password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      required
                      minLength={6}
                      placeholder="At least 6 characters"
                      className="w-full rounded-xl border border-[#E8DFD2] bg-white py-2 pl-9 pr-3 text-sm text-[#1F1B18] focus:border-[#D94826] focus:outline-none"
                    />
                  </div>
                </div>
              </>
            )}

            {mode !== "login" && (
              <>
                <div>
                  <label htmlFor="auth-address" className="block text-[11px] font-bold uppercase tracking-wider text-[#6F655C]">
                    Delivery Address
                  </label>
                  <div className="relative mt-1">
                    <MapPin className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                    <input
                      id="auth-address"
                      name="address"
                      type="text"
                      value={address}
                      onChange={(e) => setAddress(e.target.value)}
                      placeholder="e.g. 50 Indiranagar, Bengaluru"
                      className="w-full rounded-xl border border-[#E8DFD2] bg-white py-2 pl-9 pr-3 text-sm text-[#1F1B18] focus:border-[#D94826] focus:outline-none"
                    />
                  </div>
                </div>

                {/* Clickable visual Diet cards with Indian food dots */}
                <div>
                  <span className="block text-[11px] font-bold uppercase tracking-wider text-[#6F655C]">
                    Diet Preference
                  </span>
                  <div className="mt-1.5 grid grid-cols-4 gap-2">
                    {DIET_OPTIONS.map((opt) => {
                      const active = diet === opt.id;
                      return (
                        <button
                          key={opt.id}
                          type="button"
                          onClick={() => setDiet(opt.id)}
                          className={`flex flex-col items-center gap-1 rounded-xl border px-2 py-2 text-xs font-semibold transition ${
                            active
                              ? "border-[#1F1B18] bg-[#1F1B18] text-[#FAF7F2] shadow-sm"
                              : "border-[#E8DFD2] bg-white text-[#574E46] hover:border-[#D94826]/40"
                          }`}
                        >
                          <span
                            className="inline-flex h-4 w-4 items-center justify-center rounded-[3px] border bg-white"
                            style={{ borderColor: opt.dot }}
                          >
                            <span className="h-2 w-2 rounded-full" style={{ backgroundColor: opt.dot }} />
                          </span>
                          <span>{opt.label}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Quick clickable Allergen pills + editable text */}
                <div>
                  <label htmlFor="auth-allergens" className="block text-[11px] font-bold uppercase tracking-wider text-[#6F655C]">
                    Allergens to Avoid
                  </label>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {QUICK_ALLERGENS.map((item) => {
                      const selected = activeAllergenSet.has(item);
                      return (
                        <button
                          key={item}
                          type="button"
                          onClick={() => toggleAllergen(item)}
                          className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold capitalize transition ${
                            selected
                              ? "border-amber-600 bg-amber-100 text-amber-900"
                              : "border-[#E8DFD2] bg-white text-[#6F655C] hover:border-amber-400"
                          }`}
                        >
                          {selected ? `✕ ${item}` : `+ ${item}`}
                        </button>
                      );
                    })}
                  </div>
                  <input
                    id="auth-allergens"
                    name="allergens"
                    type="text"
                    value={allergens}
                    onChange={(e) => setAllergens(e.target.value)}
                    placeholder="Or type comma-separated allergens"
                    className="mt-2 w-full rounded-xl border border-[#E8DFD2] bg-white px-3 py-2 text-xs text-[#1F1B18] focus:border-[#D94826] focus:outline-none"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label htmlFor="auth-city" className="block text-[11px] font-bold uppercase tracking-wider text-[#6F655C]">
                      City
                    </label>
                    <input
                      id="auth-city"
                      name="city"
                      type="text"
                      value={city}
                      onChange={(e) => setCity(e.target.value)}
                      placeholder="Bengaluru"
                      className="mt-1 w-full rounded-xl border border-[#E8DFD2] bg-white px-3 py-2 text-sm text-[#1F1B18] focus:border-[#D94826] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label htmlFor="auth-budget" className="block text-[11px] font-bold uppercase tracking-wider text-[#6F655C]">
                      Budget (₹)
                    </label>
                    <div className="relative mt-1">
                      <Wallet className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                      <input
                        id="auth-budget"
                        name="budget"
                        type="number"
                        value={budget}
                        onChange={(e) => setBudget(e.target.value)}
                        placeholder="500"
                        className="w-full rounded-xl border border-[#E8DFD2] bg-white py-2 pl-9 pr-3 text-sm text-[#1F1B18] focus:border-[#D94826] focus:outline-none"
                      />
                    </div>
                  </div>
                </div>
              </>
            )}

            <button
              type="submit"
              disabled={saving}
              className="w-full rounded-full bg-[#D94826] py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#BD3A1C] disabled:opacity-60"
            >
              {saving
                ? "Please wait..."
                : mode === "login"
                ? "Log In"
                : mode === "signup"
                ? "Create Account & Log In"
                : profile?.email
                ? "Save Profile Changes"
                : "Save & Create Fresh Test Token"}
            </button>

            {profile?.email && (
              <button
                type="button"
                onClick={() => {
                  onClose();
                  requestSignOut();
                }}
                className="w-full rounded-full border border-rose-200 bg-rose-50 py-2 text-xs font-semibold text-rose-700 transition hover:bg-rose-100"
              >
                Sign Out of {profile.email}
              </button>
            )}
          </form>
        </div>
      </div>
    </div>
  );
}
