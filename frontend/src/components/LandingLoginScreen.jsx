import React, { useState } from "react";
import { ArrowRight, Lock, LogIn, Mail, MapPin, ShieldCheck, User, UserPlus, Wallet } from "lucide-react";
import { useApp } from "../context/AppContext.jsx";
import { DeliveryJourneyBg } from "./DeliveryJourneyBg.jsx";

const DIET_OPTIONS = [
  { id: "veg", label: "Veg", dot: "#15803D" },
  { id: "jain", label: "Jain", dot: "#047857" },
  { id: "eggetarian", label: "Egg", dot: "#D97706" },
  { id: "nonveg", label: "Non-Veg", dot: "#DC2626" },
];

export function LandingLoginScreen({ onEnter }) {
  const { loginSession, signupSession, showToast } = useApp();
  const [mode, setMode] = useState("login"); // login | signup
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [address, setAddress] = useState("");
  const [diet, setDiet] = useState("veg");
  const [allergens, setAllergens] = useState("");
  const [city, setCity] = useState("Bengaluru");
  const [budget, setBudget] = useState("500");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        await loginSession({ email, password });
      } else {
        await signupSession({
          name: name || "Twiggy User",
          email,
          password,
          address: address || null,
          diet,
          allergens: String(allergens || "")
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          city: city || null,
          budget: budget ? Number(budget) : null,
        });
      }
      onEnter();
    } catch (err) {
      setError(err.message || "Authentication failed.");
      showToast(err.message || "Authentication failed.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#FAF7F2] text-[#1F1B18]">
      {/* Auto-playing food-delivery process animation clearly visible behind Login */}
      <DeliveryJourneyBg autoPlay prominent />

      <div className="relative z-10 mx-auto flex min-h-screen max-w-6xl flex-col justify-center px-5 py-8 sm:px-8">
        <div className="grid grid-cols-1 items-center gap-10 md:grid-cols-12">
          {/* Left: Clean brand headline + 4-step delivery journey (NO dishes here!) */}
          <div className="md:col-span-6 lg:col-span-7 space-y-5">
            <div className="inline-flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#D94826] text-white shadow-[0_8px_20px_-6px_rgba(217,72,38,0.65)]">
                <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M4 17h16" />
                  <path d="M6 17a6 6 0 0 1 12 0" />
                  <circle cx="12" cy="9" r="1.2" fill="currentColor" />
                </svg>
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="font-display text-3xl font-extrabold leading-none tracking-[-0.03em] text-[#1F1B18]">
                    Twiggy
                  </h1>
                  <span className="rounded-full bg-[#1F1B18] px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-[0.12em] text-[#F4B860]">
                    genie
                  </span>
                </div>
                <p className="mt-1 text-[10px] font-semibold uppercase tracking-[0.18em] text-[#6F655C]">
                  Fresh · Safe · Delivered
                </p>
              </div>
            </div>

            <h2 className="font-display text-4xl font-bold leading-[1.08] tracking-tight text-[#1F1B18] sm:text-5xl">
              From sizzling pan to your <span className="italic font-medium text-[#D94826]">doorstep</span>.
            </h2>

            <p className="max-w-md text-sm leading-relaxed text-[#4F463F]">
              Watch your meal move live — cooked fresh, picked up by our rider, tracked on the way, and handed safely to your door.
            </p>
          </div>

          {/* Right: Warm editorial Login / Sign Up card */}
          <div className="md:col-span-6 lg:col-span-5">
            <div className="overflow-hidden rounded-[2rem] border border-[#E8DFD2] bg-white/92 shadow-[0_24px_60px_-24px_rgba(31,27,24,0.35)] backdrop-blur-md">
              <div className="bg-[#1F1B18] px-6 py-5 text-[#FAF7F2]">
                <h3 className="font-display text-2xl font-bold">
                  {mode === "login" ? "Welcome back" : "Create your account"}
                </h3>
                <p className="mt-0.5 text-xs text-[#CFC4B8]">
                  Your cart, orders & food preferences stay private to you.
                </p>
              </div>

              <div className="p-6">
                <div className="grid grid-cols-2 gap-1 rounded-full border border-[#E8DFD2] bg-[#FAF7F2] p-1 text-xs font-semibold">
                  <button
                    type="button"
                    onClick={() => {
                      setMode("login");
                      setError("");
                    }}
                    className={`inline-flex items-center justify-center gap-1.5 rounded-full py-2 transition ${
                      mode === "login" ? "bg-[#1F1B18] text-[#FAF7F2]" : "text-[#6F655C] hover:text-[#1F1B18]"
                    }`}
                  >
                    <LogIn className="h-3.5 w-3.5" /> Log In
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMode("signup");
                      setError("");
                    }}
                    className={`inline-flex items-center justify-center gap-1.5 rounded-full py-2 transition ${
                      mode === "signup" ? "bg-[#1F1B18] text-[#FAF7F2]" : "text-[#6F655C] hover:text-[#1F1B18]"
                    }`}
                  >
                    <UserPlus className="h-3.5 w-3.5" /> Sign Up
                  </button>
                </div>

                {error && (
                  <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
                    {error}
                  </div>
                )}

                <form onSubmit={handleSubmit} className="mt-4 space-y-3">
                  {mode === "signup" && (
                    <div className="relative">
                      <User className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                      <input
                        type="text"
                        required
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        placeholder="Full name"
                        className="w-full rounded-xl border border-[#E8DFD2] bg-[#FAF7F2] py-2 pl-9 pr-3 text-sm focus:border-[#D94826] focus:bg-white focus:outline-none"
                      />
                    </div>
                  )}

                  <div className="relative">
                    <Mail className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="Email address"
                      className="w-full rounded-xl border border-[#E8DFD2] bg-[#FAF7F2] py-2 pl-9 pr-3 text-sm focus:border-[#D94826] focus:bg-white focus:outline-none"
                    />
                  </div>

                  <div className="relative">
                    <Lock className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                    <input
                      type="password"
                      required
                      minLength={6}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Password (min 6 characters)"
                      className="w-full rounded-xl border border-[#E8DFD2] bg-[#FAF7F2] py-2 pl-9 pr-3 text-sm focus:border-[#D94826] focus:bg-white focus:outline-none"
                    />
                  </div>

                  {mode === "signup" && (
                    <>
                      <div className="relative">
                        <MapPin className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                        <input
                          type="text"
                          value={address}
                          onChange={(e) => setAddress(e.target.value)}
                          placeholder="Delivery address (optional)"
                          className="w-full rounded-xl border border-[#E8DFD2] bg-[#FAF7F2] py-2 pl-9 pr-3 text-sm focus:border-[#D94826] focus:bg-white focus:outline-none"
                        />
                      </div>

                      <div className="grid grid-cols-4 gap-1.5">
                        {DIET_OPTIONS.map((opt) => (
                          <button
                            key={opt.id}
                            type="button"
                            onClick={() => setDiet(opt.id)}
                            className={`flex flex-col items-center gap-0.5 rounded-xl border py-1.5 text-[11px] font-semibold transition ${
                              diet === opt.id
                                ? "border-[#1F1B18] bg-[#1F1B18] text-white"
                                : "border-[#E8DFD2] bg-[#FAF7F2] text-[#574E46]"
                            }`}
                          >
                            <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: opt.dot }} />
                            {opt.label}
                          </button>
                        ))}
                      </div>

                      <input
                        type="text"
                        value={allergens}
                        onChange={(e) => setAllergens(e.target.value)}
                        placeholder="Allergens (optional, e.g. peanut)"
                        className="w-full rounded-xl border border-[#E8DFD2] bg-[#FAF7F2] px-3 py-2 text-xs focus:border-[#D94826] focus:bg-white focus:outline-none"
                      />

                      <div className="grid grid-cols-2 gap-2.5">
                        <input
                          type="text"
                          value={city}
                          onChange={(e) => setCity(e.target.value)}
                          placeholder="City"
                          className="w-full rounded-xl border border-[#E8DFD2] bg-[#FAF7F2] px-3 py-2 text-xs focus:border-[#D94826] focus:bg-white focus:outline-none"
                        />
                        <div className="relative">
                          <Wallet className="absolute left-2.5 top-2 h-3.5 w-3.5 text-[#9B8E82]" />
                          <input
                            type="number"
                            value={budget}
                            onChange={(e) => setBudget(e.target.value)}
                            placeholder="Budget ₹"
                            className="w-full rounded-xl border border-[#E8DFD2] bg-[#FAF7F2] py-2 pl-8 pr-2 text-xs focus:border-[#D94826] focus:bg-white focus:outline-none"
                          />
                        </div>
                      </div>
                    </>
                  )}

                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#D94826] py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#BD3A1C] disabled:opacity-60"
                  >
                    {submitting
                      ? "Please wait..."
                      : mode === "login"
                      ? "Log In & Explore Kitchens"
                      : "Create Account & Explore"}
                    <ArrowRight className="h-4 w-4" />
                  </button>
                </form>

                <button
                  type="button"
                  onClick={onEnter}
                  className="mt-3 w-full rounded-full border border-[#E8DFD2] bg-[#FAF7F2] py-2 text-xs font-semibold text-[#574E46] transition hover:bg-[#EFE8DC] hover:text-[#1F1B18]"
                >
                  Continue as Guest
                </button>

                <p className="mt-3 flex items-center justify-center gap-1 text-[10px] text-[#8C7F74]">
                  <ShieldCheck className="h-3 w-3 text-emerald-700" />
                  Allergy & diet safety checked on every order
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
