import React, { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Clock, Flame, Minus, Plus, X, Ban, Users } from "lucide-react";
import { api } from "../services/api.js";
import { useApp } from "../context/AppContext.jsx";
import { HeroScene3D } from "./HeroScene3D.jsx";

function DietDot({ type }) {
  const t = String(type || "").toLowerCase();
  const color = t === "nonveg" ? "#DC2626" : t === "eggetarian" || t === "egg" ? "#D97706" : "#15803D";
  return (
    <span
      className="inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-[3px] border"
      style={{ borderColor: color }}
      title={t || "unknown"}
    >
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: color }} />
    </span>
  );
}

export function MenuModal({ restaurant, onClose, onStartGroup }) {
  const { token, cart, refreshCart, showToast } = useApp();
  const [menu, setMenu] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [addingId, setAddingId] = useState(null);
  const [safeOnly, setSafeOnly] = useState(false);

  const qtyByDish = useMemo(() => {
    const map = {};
    (cart?.items || []).forEach((item) => {
      map[item.dish_id] = item.quantity;
    });
    return map;
  }, [cart]);

  const differentRestaurantInCart =
    cart?.restaurant_id && restaurant && cart.restaurant_id !== restaurant.id && (cart?.item_count || 0) > 0;

  useEffect(() => {
    if (!restaurant) return;
    setLoading(true);
    setError("");
    setSafeOnly(false);
    api
      .getMenu(restaurant.id, token, true)
      .then(setMenu)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [restaurant, token]);

  if (!restaurant) return null;

  const handleAdd = async (dish) => {
    setAddingId(dish.id);
    setError("");
    try {
      await api.addToCart(dish.id, 1, token);
      await refreshCart(token);
      showToast(`Added ${dish.name} to cart`, "success");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setAddingId(null);
    }
  };

  const handleUpdateQty = async (dish, nextQty) => {
    setAddingId(dish.id);
    setError("");
    try {
      await api.updateCartItem(dish.id, nextQty, token);
      await refreshCart(token);
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setAddingId(null);
    }
  };

  const handleClearAndStay = async () => {
    setError("");
    try {
      await api.clearCart(token);
      await refreshCart(token);
      showToast("Cart cleared — you can add items from this restaurant now!", "info");
    } catch (err) {
      setError(err.message);
    }
  };

  const allDishes = menu?.dishes || [];
  const visibleDishes = safeOnly ? allDishes.filter((d) => (d.safety?.status || "safe") === "safe") : allDishes;
  const safeCount = allDishes.filter((d) => (d.safety?.status || "safe") === "safe").length;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#1F1B18]/60 p-3 backdrop-blur-sm sm:p-4">
      <div className="flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-[1.75rem] border border-[#E8DFD2] bg-[#FAF7F2] shadow-2xl">
        {/* Espresso editorial header with live matching Three.js 3D dish */}
        <div className="relative flex items-center justify-between gap-4 overflow-hidden bg-[#1F1B18] px-6 py-5 text-[#FAF7F2]">
          <div className="pointer-events-none absolute -right-12 -top-12 h-44 w-44 rounded-full bg-[#D94826]/25 blur-3xl" />

          <div className="relative z-10 min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#F4B860]">
                {restaurant.cuisine} · {restaurant.city}
              </span>
              <span
                className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                  restaurant.is_open ? "bg-emerald-600/90 text-white" : "bg-white/15 text-[#E8DFD2]"
                }`}
              >
                {restaurant.is_open ? "OPEN NOW" : "CLOSED NOW"}
              </span>
            </div>
            <h2 className="mt-1 font-display text-2xl font-bold tracking-tight sm:text-3xl">
              {restaurant.name}
            </h2>
            <p className="mt-1 text-xs text-[#CFC4B8]">
              {restaurant.opening_hours ? `Hours: ${restaurant.opening_hours} IST · ` : ""}
              {restaurant.is_open
                ? `${safeCount} of ${allDishes.length} dishes safe for your profile`
                : "Currently closed — browsing menu only (orders blocked)"}
            </p>

            <div className="mt-3 flex flex-wrap items-center gap-2">
              {restaurant.is_open && onStartGroup && (
                <button
                  onClick={() => onStartGroup(restaurant)}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#D94826] px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-[#BD3A1C]"
                >
                  <Users className="h-3.5 w-3.5" /> Start Group Order
                </button>
              )}
              <button
                type="button"
                onClick={() => setSafeOnly((v) => !v)}
                className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                  safeOnly
                    ? "border-emerald-400 bg-emerald-600 text-white"
                    : "border-white/20 bg-white/10 text-[#FAF7F2] hover:bg-white/20"
                }`}
              >
                {safeOnly ? "Showing Safe Only ✓" : `Safe for Me (${safeCount})`}
              </button>
            </div>
          </div>

          <div className="relative z-10 hidden h-28 w-36 shrink-0 sm:block">
            <HeroScene3D cuisine={restaurant.cuisine} />
          </div>

          <button
            onClick={onClose}
            aria-label="Close menu"
            className="absolute right-4 top-4 z-20 rounded-full bg-white/10 p-1.5 text-[#FAF7F2] transition hover:bg-white/20"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Warm cream menu list */}
        <div className="flex-1 overflow-y-auto p-5">
          {differentRestaurantInCart && (
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
              <span>
                Your cart currently has <strong>{cart.item_count} item(s)</strong> from{" "}
                <strong>{cart.restaurant_name}</strong>. Clear it to order from {restaurant.name}.
              </span>
              <button
                onClick={handleClearAndStay}
                className="rounded-full bg-amber-700 px-3 py-1 text-[11px] font-semibold text-white hover:bg-amber-800"
              >
                Clear Cart
              </button>
            </div>
          )}

          {loading && <p className="py-8 text-center text-sm text-[#6F655C]">Preparing menu...</p>}
          {error && <p className="mb-3 rounded-2xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">{error}</p>}

          {!loading && menu && (
            <div className="space-y-3">
              {visibleDishes.length === 0 && (
                <p className="py-8 text-center text-sm text-[#6F655C]">No matching dishes found.</p>
              )}
              {visibleDishes.map((dish) => {
                const status = dish.safety?.status || "safe";
                const blocked = status !== "safe" || !menu.is_open || !dish.is_available;
                return (
                  <div
                    key={dish.id}
                    className={`rounded-2xl border p-4 transition ${
                      status === "safe"
                        ? "border-[#E8DFD2] bg-white hover:border-[#D94826]/35 hover:shadow-sm"
                        : "border-amber-200/80 bg-[#FFF8F1]"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <DietDot type={dish.dietary_type} />
                          <h3 className="font-display text-base font-bold text-[#1F1B18]">{dish.name}</h3>
                          {status === "safe" ? (
                            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                              <CheckCircle2 className="h-3 w-3" /> Safe
                            </span>
                          ) : status === "unverified" ? (
                            <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                              <AlertTriangle className="h-3 w-3" /> Unverified
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-800">
                              <Ban className="h-3 w-3" /> Restricted
                            </span>
                          )}
                        </div>

                        {dish.description && (
                          <p className="mt-1 text-xs text-[#6F655C]">{dish.description}</p>
                        )}

                        <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] font-medium text-[#6F655C]">
                          <span className="rounded-full bg-[#FAF7F2] px-2 py-0.5 border border-[#EFE8DC]">
                            Allergens: {dish.allergens ? (dish.allergens.length ? dish.allergens.join(", ") : "None") : "Unknown"}
                          </span>
                          {dish.preparation_time_minutes != null && (
                            <span className="inline-flex items-center gap-1 rounded-full bg-[#FAF7F2] px-2 py-0.5 border border-[#EFE8DC]">
                              <Clock className="h-3 w-3 text-[#8C7F74]" /> {dish.preparation_time_minutes}m
                            </span>
                          )}
                          {dish.spice_level != null && (
                            <span className="inline-flex items-center gap-0.5 rounded-full bg-[#FAF7F2] px-2 py-0.5 border border-[#EFE8DC]" title={`Spice level ${dish.spice_level}/5`}>
                              {Array.from({ length: Math.min(5, dish.spice_level) }).map((_, idx) => (
                                <Flame key={idx} className="h-3 w-3 fill-[#D94826] text-[#D94826]" />
                              ))}
                            </span>
                          )}
                        </div>

                        {dish.safety?.reasons?.length > 0 && (
                          <p className="mt-1.5 text-[11px] font-medium text-amber-900">
                            {dish.safety.reasons.join(" ")}
                          </p>
                        )}
                      </div>

                      <div className="flex shrink-0 flex-col items-end gap-2">
                        <span className="text-sm font-extrabold text-[#1F1B18]">
                          ₹{Number(dish.price).toFixed(2)}
                        </span>
                        {(qtyByDish[dish.id] || 0) > 0 && !blocked ? (
                          <div className="inline-flex items-center gap-1.5 rounded-full border border-[#D94826]/30 bg-[#FFF4EE] px-1.5 py-1">
                            <button
                              onClick={() => handleUpdateQty(dish, qtyByDish[dish.id] - 1)}
                              disabled={addingId === dish.id}
                              aria-label={`Remove one ${dish.name}`}
                              className="rounded-full bg-white p-1 text-[#D94826] shadow-sm hover:bg-[#FEE8DC] disabled:opacity-50"
                            >
                              <Minus className="h-3 w-3" />
                            </button>
                            <span className="min-w-[20px] text-center text-xs font-bold text-[#1F1B18]">
                              {qtyByDish[dish.id]}
                            </span>
                            <button
                              onClick={() => handleUpdateQty(dish, qtyByDish[dish.id] + 1)}
                              disabled={addingId === dish.id}
                              aria-label={`Add one more ${dish.name}`}
                              className="rounded-full bg-[#D94826] p-1 text-white shadow-sm hover:bg-[#BD3A1C] disabled:opacity-50"
                            >
                              <Plus className="h-3 w-3" />
                            </button>
                          </div>
                        ) : (
                          <button
                            onClick={() => handleAdd(dish)}
                            disabled={blocked || addingId === dish.id}
                            className="inline-flex items-center gap-1 rounded-full bg-[#1F1B18] px-3.5 py-1.5 text-xs font-semibold text-[#FAF7F2] transition hover:bg-[#D94826] disabled:cursor-not-allowed disabled:bg-[#E0D7CB] disabled:text-[#8C7F74]"
                          >
                            <Plus className="h-3.5 w-3.5" />
                            {addingId === dish.id ? "Adding..." : "Add"}
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {(cart?.item_count || 0) > 0 && !differentRestaurantInCart && (
          <div className="flex items-center justify-between border-t border-[#E8DFD2] bg-white px-6 py-3.5 text-xs">
            <span className="font-bold text-[#1F1B18]">
              {cart.item_count} item{cart.item_count > 1 ? "s" : ""} in cart · ₹{Number(cart.total_amount || 0).toFixed(2)}
            </span>
            <button
              onClick={onClose}
              className="rounded-full bg-[#1F1B18] px-4 py-1.5 font-semibold text-[#FAF7F2] transition hover:bg-[#D94826]"
            >
              Done
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
