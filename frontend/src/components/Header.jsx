import React from "react";
import { LogIn, LogOut, Package, ShoppingBag, UserCheck, UserPlus, UtensilsCrossed } from "lucide-react";
import { useApp } from "../context/AppContext.jsx";

export function Header({ activeTab, setActiveTab, onOpenCart, onOpenAuth }) {
  const { profile, cart, health, requestSignOut } = useApp();
  const isSignedIn = Boolean(profile?.email);

  return (
    <header className="sticky top-0 z-30 border-b border-[#E8DFD2] bg-[#FAF7F2]/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-2 px-4 py-3.5 sm:px-6">
        <button
          onClick={() => setActiveTab("discover")}
          className="flex items-center gap-2.5 text-left group"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#D94826] text-white shadow-[0_6px_16px_-6px_rgba(217,72,38,0.65)] transition group-hover:bg-[#1F1B18]">
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M4 17h16" />
              <path d="M6 17a6 6 0 0 1 12 0" />
              <circle cx="12" cy="9" r="1.2" fill="currentColor" />
            </svg>
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="font-display text-2xl font-extrabold leading-none tracking-[-0.03em] text-[#1F1B18]">
                Twiggy
              </span>
              <span className="rounded-full bg-[#1F1B18] px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.1em] text-[#F4B860]">
                genie
              </span>
            </div>
            <p className="mt-1 hidden text-[10px] font-semibold uppercase tracking-[0.16em] text-[#8C7F74] sm:block">
              Fresh · Safe · Delivered
            </p>
          </div>
        </button>

        <nav className="hidden items-center gap-1 rounded-full border border-[#E8DFD2] bg-white p-1 md:flex">
          <button
            onClick={() => setActiveTab("discover")}
            className={`inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-semibold transition ${
              activeTab === "discover"
                ? "bg-[#1F1B18] text-[#FAF7F2]"
                : "text-[#6F655C] hover:text-[#1F1B18]"
            }`}
          >
            <UtensilsCrossed className="h-3.5 w-3.5" />
            Discover
          </button>
          <button
            onClick={() => setActiveTab("orders")}
            className={`inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-semibold transition ${
              activeTab === "orders"
                ? "bg-[#1F1B18] text-[#FAF7F2]"
                : "text-[#6F655C] hover:text-[#1F1B18]"
            }`}
          >
            <Package className="h-3.5 w-3.5" />
            Orders
          </button>
        </nav>

        <div className="flex flex-wrap items-center justify-end gap-1.5 sm:gap-2">
          <button
            onClick={() => onOpenAuth("profile")}
            title="Dietary & allergen profile"
            className="flex items-center gap-1.5 rounded-full border border-[#E8DFD2] bg-white px-3 py-1.5 text-xs font-semibold text-[#1F1B18] transition hover:border-[#D94826]/40"
          >
            <UserCheck className="h-3.5 w-3.5 text-emerald-700" />
            <span className="capitalize">{profile?.diet || "veg"}</span>
            {profile?.allergens?.length > 0 && (
              <span className="hidden rounded-full bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800 sm:inline">
                -{profile.allergens.length}
              </span>
            )}
          </button>

          {isSignedIn ? (
            <>
              <button
                onClick={() => onOpenAuth("profile")}
                title={`Signed in as ${profile.email}`}
                className="hidden items-center gap-1 rounded-full bg-[#EFE9DF] px-3 py-1.5 text-xs font-semibold text-[#1F1B18] hover:bg-[#E5DCD0] sm:inline-flex"
              >
                {profile.name}
              </button>
              <button
                onClick={requestSignOut}
                title="Sign out of account"
                aria-label="Sign out"
                className="inline-flex items-center gap-1 rounded-full border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 transition hover:bg-rose-100"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Sign Out</span>
              </button>
            </>
          ) : (
            <>
              <button
                onClick={() => onOpenAuth("login")}
                title="Log in"
                aria-label="Log in"
                className="inline-flex items-center gap-1 rounded-full border border-[#E8DFD2] bg-white px-3 py-1.5 text-xs font-semibold text-[#1F1B18] transition hover:border-[#1F1B18]/40"
              >
                <LogIn className="h-3.5 w-3.5 text-[#6F655C]" />
                <span className="hidden sm:inline">Log In</span>
              </button>
              <button
                onClick={() => onOpenAuth("signup")}
                title="Sign up"
                aria-label="Sign up"
                className="inline-flex items-center gap-1 rounded-full bg-[#D94826] px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-[#BD3A1C]"
              >
                <UserPlus className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Sign Up</span>
              </button>
            </>
          )}

          <button
            onClick={onOpenCart}
            className="relative flex items-center gap-1.5 rounded-full bg-[#1F1B18] px-3.5 py-1.5 text-xs font-semibold text-[#FAF7F2] shadow-sm transition hover:bg-[#332C27]"
          >
            <ShoppingBag className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Cart</span>
            <span className="rounded-full bg-[#D94826] px-1.5 py-0.5 text-[10px] font-bold text-white">
              {cart?.item_count || 0}
            </span>
          </button>
        </div>
      </div>

      <div className="flex gap-1 border-t border-[#E8DFD2] bg-[#FAF7F2] px-4 py-1.5 md:hidden">
        <button
          onClick={() => setActiveTab("discover")}
          className={`flex-1 rounded-full py-1.5 text-xs font-semibold ${
            activeTab === "discover" ? "bg-[#1F1B18] text-white" : "text-[#6F655C]"
          }`}
        >
          Discover
        </button>
        <button
          onClick={() => setActiveTab("orders")}
          className={`flex-1 rounded-full py-1.5 text-xs font-semibold ${
            activeTab === "orders" ? "bg-[#1F1B18] text-white" : "text-[#6F655C]"
          }`}
        >
          Orders
        </button>
      </div>
    </header>
  );
}
