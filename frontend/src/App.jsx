import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, CloudSun, MapPin, Search, Sparkles } from "lucide-react";
import { AppProvider, useApp } from "./context/AppContext.jsx";
import { api } from "./services/api.js";
import { Header } from "./components/Header.jsx";
import { ChatPanel } from "./components/ChatPanel.jsx";
import { RestaurantCard } from "./components/RestaurantCard.jsx";
import { MenuModal } from "./components/MenuModal.jsx";
import { CartDrawer } from "./components/CartDrawer.jsx";
import { ProfileModal } from "./components/ProfileModal.jsx";
import { OrderTrackingPanel } from "./components/OrderTrackingPanel.jsx";
import { GroupOrderPage } from "./components/GroupOrderPage.jsx";
import { HeroScene3D } from "./components/HeroScene3D.jsx";
import { DeliveryJourneyBg } from "./components/DeliveryJourneyBg.jsx";
import { LandingLoginScreen } from "./components/LandingLoginScreen.jsx";

const CUISINE_CHIPS = ["All", "South Indian", "North Indian", "Chinese", "Biryani", "Street Food", "Desserts"];

function MainApp() {
  const { token, profile, health, toast, showToast, confirmSignOutOpen, setConfirmSignOutOpen, signOutSession } = useApp();
  const [groupCode, setGroupCode] = useState(() => {
    const match = window.location.pathname.match(/^\/group\/([A-Za-z0-9-]+)$/);
    return match ? match[1].toUpperCase() : null;
  });
  const [activeTab, setActiveTab] = useState("discover");
  const [query, setQuery] = useState("");
  const [city, setCity] = useState("");
  const [openOnly, setOpenOnly] = useState(false);
  const [restaurants, setRestaurants] = useState([]);
  const [cities, setCities] = useState([]);
  const [ambient, setAmbient] = useState(null);
  const [loading, setLoading] = useState(false);
  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [cartOpen, setCartOpen] = useState(false);
  const [authModal, setAuthModal] = useState({ open: false, mode: "login" });
  const [chatOpen, setChatOpen] = useState(false);
  const [enteredApp, setEnteredApp] = useState(() => sessionStorage.getItem("twiggy_entered") === "1");

  const loadRestaurants = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.searchRestaurants({ query, city, open_only: openOnly, limit: 30 }, token);
      setRestaurants(res.restaurants || []);
    } catch {
      setRestaurants([]);
    } finally {
      setLoading(false);
    }
  }, [query, city, openOnly, token]);

  useEffect(() => {
    api.getCities().then(setCities).catch(() => {});
  }, []);

  useEffect(() => {
    api.getContext(city || "Bengaluru").then(setAmbient).catch(() => {});
  }, [city]);

  useEffect(() => {
    if (!token) return;
    const timer = setTimeout(() => {
      loadRestaurants();
    }, 250);
  return () => clearTimeout(timer);
  }, [token, loadRestaurants]);

  const showLandingLogin = !groupCode && !profile?.email && !enteredApp;
  if (showLandingLogin) {
    return (
      <>
        <LandingLoginScreen
          onEnter={() => {
            sessionStorage.setItem("twiggy_entered", "1");
            setEnteredApp(true);
          }}
        />
        {toast && (
          <div
            className={`fixed bottom-4 right-4 z-[100] rounded-xl px-4 py-2.5 text-xs font-semibold text-white shadow-lg ${
              toast.type === "error" ? "bg-rose-600" : toast.type === "success" ? "bg-emerald-600" : "bg-slate-800"
            }`}
          >
            {toast.message}
          </div>
        )}
      </>
    );
  }

  return (
    <div className="relative min-h-screen bg-[#FAF7F2] text-[#1F1B18]">
      <DeliveryJourneyBg />
      <div className="relative z-10">
      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onOpenCart={() => setCartOpen(true)}
        onOpenAuth={(mode) => setAuthModal({ open: true, mode })}
      />

      {toast && (
        <div
          className={`fixed bottom-4 right-4 z-[100] rounded-xl px-4 py-2.5 text-xs font-semibold text-white shadow-lg ${
            toast.type === "error" ? "bg-rose-600" : toast.type === "success" ? "bg-emerald-600" : "bg-slate-800"
          }`}
        >
          {toast.message}
        </div>
      )}

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {health && health.dataset_loaded === false && (
          <div className="mb-5 flex items-start gap-2.5 rounded-2xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-900">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <div>
              <strong>Official dataset not imported yet.</strong> Place <code>twiggy_genie_v1.zip</code> in the
              project root (<code>d:\Online_food\</code>) and run{" "}
              <code>python backend/app/seed/import_dataset.py</code>. No fake restaurant or dish data is shown.
            </div>
          </div>
        )}

        {groupCode ? (
          <GroupOrderPage
            joinCode={groupCode}
            onBack={() => {
              window.history.pushState({}, "", "/");
              setGroupCode(null);
            }}
            onOrderPlaced={() => {
              window.history.pushState({}, "", "/");
              setGroupCode(null);
              setActiveTab("orders");
            }}
          />
        ) : activeTab === "discover" ? (
          <div className="space-y-6">
            {/* Editorial espresso hero with interactive Three.js 3D serving bowl */}
            <div className="relative overflow-hidden rounded-[2rem] border border-[#302822] bg-[#1F1B18] text-[#FAF7F2] shadow-[0_24px_60px_-24px_rgba(31,27,24,0.55)]">
              <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-[#D94826]/25 blur-3xl" />
              <div className="pointer-events-none absolute -bottom-24 left-12 h-64 w-64 rounded-full bg-[#E67E22]/15 blur-3xl" />

              <div className="relative z-10 grid grid-cols-1 items-center gap-4 px-6 py-7 sm:px-10 sm:py-8 lg:grid-cols-12">
                <div className="lg:col-span-7 space-y-4">
                  <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
                    <span className="rounded-full border border-[#FAF7F2]/15 bg-[#FAF7F2]/10 px-3 py-1 uppercase tracking-[0.14em] text-[#F4D9B6]">
                      6 Cities · 120 Kitchens
                    </span>
                    {ambient && (
                      <span className="inline-flex items-center gap-1.5 rounded-full border border-[#FAF7F2]/15 bg-[#FAF7F2]/10 px-3 py-1 text-[#FAF7F2]/90">
                        <CloudSun className="h-3.5 w-3.5 text-[#F4B860]" />
                        <span className="capitalize">{ambient.meal_slot}</span>
                        <span>·</span>
                        <span>{ambient.time_ist}</span>
                        {ambient.weather && (
                          <>
                            <span>·</span>
                            <span>{ambient.weather.city} {ambient.weather.temperature_c}°C</span>
                          </>
                        )}
                      </span>
                    )}
                  </div>

                  <h2 className="font-display text-3xl font-bold leading-[1.1] tracking-tight sm:text-4xl lg:text-[2.75rem]">
                    Good food, chosen with <span className="italic font-medium text-[#F4976C]">human care</span>.
                  </h2>

                  <p className="max-w-lg text-xs leading-relaxed text-[#CFC4B8] sm:text-sm">
                    Browse real menus filtered by your diet and allergies, speak in English or Hinglish, invite friends via a shared Group Order link, and confirm safely before every checkout.
                  </p>

                  {/* Refined one-click cuisine pills */}
                  <div className="flex flex-wrap gap-2 pt-1">
                    {CUISINE_CHIPS.map((chip) => {
                      const active = (chip === "All" && !query) || query.toLowerCase() === chip.toLowerCase();
                      return (
                        <button
                          key={chip}
                          type="button"
                          onClick={() => setQuery(chip === "All" ? "" : chip)}
                          className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                            active
                              ? "bg-[#D94826] text-white shadow-sm"
                              : "border border-[#FAF7F2]/20 bg-[#FAF7F2]/5 text-[#EFE8DC] hover:bg-[#FAF7F2]/15"
                          }`}
                        >
                          {chip}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Live interactive Three.js 3D bowl centerpiece */}
                <div className="relative h-56 w-full sm:h-64 lg:col-span-5 lg:h-72">
                  <HeroScene3D cuisine={query || "All"} />
                </div>
              </div>
            </div>

            {/* Distinct one-click City selector pills */}
            <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-[#E8DFD2] bg-white px-4 py-3 shadow-sm">
              <span className="mr-1 inline-flex items-center gap-1 text-xs font-bold text-[#1F1B18]">
                <MapPin className="h-3.5 w-3.5 text-[#D94826]" /> City:
              </span>
              {["", ...cities].map((c) => {
                const active = city === c;
                return (
                  <button
                    key={c || "all"}
                    type="button"
                    onClick={() => setCity(c)}
                    className={`rounded-full px-3.5 py-1 text-xs font-semibold transition ${
                      active
                        ? "bg-[#1F1B18] text-[#FAF7F2] shadow-sm"
                        : "bg-[#F5EFE6] text-[#574E46] hover:bg-[#EAE0D3] hover:text-[#1F1B18]"
                    }`}
                  >
                    {c || "All Cities"}
                  </button>
                );
              })}
            </div>

            {/* Full-width Zomato-style search bar & 3-column grid */}
            <section className="space-y-4">
              <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-[#E8DFD2] bg-white p-3 shadow-sm">
                <div className="relative flex-1 min-w-[200px]">
                  <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#9B8E82]" />
                  <input
                    id="restaurant-search"
                    name="restaurant-search"
                    type="text"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Search restaurants or cuisines..."
                    className="w-full rounded-xl border border-[#E8DFD2] bg-[#FAF7F2] py-2 pl-9 pr-3 text-xs text-[#1F1B18] focus:border-[#D94826] focus:bg-white focus:outline-none"
                  />
                </div>
                <label className="flex cursor-pointer items-center gap-1.5 rounded-xl border border-[#E8DFD2] bg-[#FAF7F2] px-3 py-2 text-xs font-semibold text-[#1F1B18] hover:bg-emerald-50">
                  <input
                    type="checkbox"
                    checked={openOnly}
                    onChange={(e) => setOpenOnly(e.target.checked)}
                    className="accent-emerald-700"
                  />
                  Open Now Only
                </label>
                <button
                  onClick={loadRestaurants}
                  className="rounded-xl bg-[#D94826] px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-[#BD3A1C]"
                >
                  Search
                </button>
              </div>

              {loading ? (
                <p className="text-sm text-slate-500">Searching restaurants...</p>
              ) : restaurants.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-[#D8CEC0] bg-white p-10 text-center text-xs text-[#6F655C]">
                  <p className="font-semibold text-[#1F1B18]">No matching restaurants found.</p>
                  <p className="mt-1">
                    Active profile filters:{" "}
                    <strong>diet: {profile?.diet || "veg"}</strong>
                    {profile?.budget ? <> · <strong>budget: ≤ ₹{profile.budget}</strong></> : null}
                    {profile?.city && !city ? <> · <strong>city: {profile.city}</strong></> : null}
                    {profile?.allergens?.length ? <> · <strong>no {profile.allergens.join(", ")}</strong></> : null}.
                    {" "}Raise your budget in <strong>Profile</strong> or try another cuisine.
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
                  {restaurants.map((r) => (
                    <RestaurantCard key={r.id} restaurant={r} onOpenMenu={setSelectedRestaurant} />
                  ))}
                </div>
              )}
            </section>
          </div>
        ) : (
          <div className="mx-auto max-w-3xl">
            <h2 className="mb-4 text-xl font-bold text-slate-900">Your Orders & Live Tracking</h2>
            <OrderTrackingPanel />
          </div>
        )}
      </main>

      <MenuModal
        restaurant={selectedRestaurant}
        onClose={() => setSelectedRestaurant(null)}
        onStartGroup={async (r) => {
          try {
            const g = await api.createGroup(r.id, token);
            setSelectedRestaurant(null);
            window.history.pushState({}, "", `/group/${g.join_code}`);
            setGroupCode(g.join_code);
            showToast(`Group ${g.join_code} created!`, "success");
          } catch (err) {
            showToast(err.message, "error");
          }
        }}
      />
      <CartDrawer
        open={cartOpen}
        onClose={() => setCartOpen(false)}
        onOrderPlaced={() => setActiveTab("orders")}
      />
      <ProfileModal
        open={authModal.open}
        initialMode={authModal.mode}
        onClose={() => setAuthModal((prev) => ({ ...prev, open: false }))}
      />

      {confirmSignOutOpen && (
        <div className="fixed inset-0 z-[90] flex items-center justify-center bg-[#1F1B18]/60 p-4 backdrop-blur-sm">
          <div className="w-full max-w-sm rounded-3xl border border-[#E8DFD2] bg-[#FAF7F2] p-6 shadow-2xl">
            <h3 className="font-display text-xl font-bold text-[#1F1B18]">
              Are you sure you want to sign out?
            </h3>
            <p className="mt-2 text-xs leading-relaxed text-[#6F655C]">
              You are signed in as{" "}
              <strong className="text-[#1F1B18]">{profile?.email || profile?.name}</strong>. Your cart and order history stay saved safely for when you log back in.
            </p>
            <div className="mt-5 flex gap-2.5">
              <button
                type="button"
                onClick={() => setConfirmSignOutOpen(false)}
                className="flex-1 rounded-full border border-[#E8DFD2] bg-white py-2 text-xs font-semibold text-[#1F1B18] transition hover:bg-[#F5EFE6]"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={async () => {
                  setConfirmSignOutOpen(false);
                  sessionStorage.removeItem("twiggy_entered");
                  setEnteredApp(false);
                  await signOutSession();
                }}
                className="flex-1 rounded-full bg-rose-600 py-2 text-xs font-semibold text-white transition hover:bg-rose-700"
              >
                Yes, Sign Out
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Floating Genie AI Assistant Popup Panel (keeps chat & Live SSE alive when minimized) */}
      <div
        className={`fixed bottom-20 right-4 z-40 w-[calc(100vw-2rem)] max-w-[400px] drop-shadow-2xl transition-all duration-200 ${
          chatOpen ? "translate-y-0 opacity-100 pointer-events-auto" : "translate-y-4 opacity-0 pointer-events-none hidden"
        }`}
      >
        <ChatPanel onClose={() => setChatOpen(false)} />
      </div>

      <button
        type="button"
        onClick={() => setChatOpen((prev) => !prev)}
        aria-label={chatOpen ? "Close Genie AI Assistant" : "Open Genie AI Assistant"}
        className="fixed bottom-5 right-5 z-40 inline-flex items-center gap-2 rounded-full border border-[#FAF7F2]/20 bg-[#1F1B18] px-5 py-3 text-sm font-semibold text-[#FAF7F2] shadow-[0_14px_30px_-10px_rgba(31,27,24,0.65)] transition hover:scale-105 hover:bg-[#D94826] active:scale-95"
      >
        <Sparkles className="h-4 w-4 text-[#F4B860]" />
        <span>{chatOpen ? "Close Genie" : "Ask Genie"}</span>
      </button>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <AppProvider>
      <MainApp />
    </AppProvider>
  );
}
