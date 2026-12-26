import React, { useCallback, useEffect, useState } from "react";
import { ArrowLeft, Copy, Plus, ShieldAlert, Trash2, Users } from "lucide-react";
import { api } from "../services/api.js";
import { useApp } from "../context/AppContext.jsx";
import { OrderConfirmationCard } from "./OrderConfirmationCard.jsx";

export function GroupOrderPage({ joinCode, onBack, onOrderPlaced }) {
  const { token, showToast, refreshCart, refreshOrders } = useApp();
  const [group, setGroup] = useState(null);
  const [menu, setMenu] = useState(null);
  const [memberName, setMemberName] = useState("");
  const [memberDiet, setMemberDiet] = useState("veg");
  const [memberAllergens, setMemberAllergens] = useState("");
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const loadGroup = useCallback(async () => {
    try {
      const g = await api.getGroup(joinCode, token);
      setGroup(g);
      setError("");
      if (!menu && g.restaurant_id) {
        const m = await api.getMenu(g.restaurant_id, null, true);
        setMenu(m);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [joinCode, token, menu]);

  useEffect(() => {
    loadGroup();
    const timer = setInterval(loadGroup, 4000);
    return () => clearInterval(timer);
  }, [loadGroup]);

  const shareUrl = `${window.location.origin}/group/${joinCode}`;

  const copyLink = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl);
      showToast("Share link copied!", "success");
    } catch {
      showToast(shareUrl, "info");
    }
  };

  const handleAdd = async (dish) => {
    if (!memberName.trim()) {
      showToast("Enter your name first so friends know whose item it is!", "error");
      return;
    }
    try {
      const updated = await api.addGroupItem(joinCode, {
        member_name: memberName.trim(),
        dish_id: dish.id,
        quantity: 1,
        member_diet: memberDiet,
        member_allergens: memberAllergens
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setGroup((prev) => ({ ...updated, is_host: prev?.is_host ?? updated.is_host }));
      showToast(`Added ${dish.name} for ${memberName.trim()}`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleRemove = async (itemId) => {
    try {
      const updated = await api.removeGroupItem(joinCode, itemId);
      setGroup((prev) => ({ ...updated, is_host: prev?.is_host ?? updated.is_host }));
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleCheckout = async () => {
    try {
      const p = await api.checkoutGroup(joinCode, token);
      setPreview(p);
      await refreshCart(token);
      showToast("Group items merged — review & confirm!", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (loading) return <div className="p-8 text-center text-sm text-slate-500">Loading group order...</div>;
  if (error || !group) {
    return (
      <div className="mx-auto max-w-xl rounded-2xl border border-rose-200 bg-rose-50 p-6 text-center text-sm text-rose-700">
        {error || "Group order not found."}
        <button onClick={onBack} className="mt-4 block mx-auto rounded-lg bg-slate-900 px-4 py-2 text-xs text-white">
          Back to Twiggy Genie
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-brand-200 bg-white p-5 shadow-sm">
        <div>
          <button onClick={onBack} className="mb-1 inline-flex items-center gap-1 text-xs text-slate-500 hover:text-slate-900">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Discovery
          </button>
          <h2 className="flex items-center gap-2 text-xl font-bold text-slate-900">
            <Users className="h-5 w-5 text-brand-500" />
            Group Order — {group.restaurant_name}
          </h2>
          <p className="text-xs text-slate-500">
            Code: <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono font-bold text-slate-800">{group.join_code}</code> · Status: <strong>{group.status}</strong> · {group.item_count} item(s)
          </p>
        </div>
        <button
          onClick={copyLink}
          className="inline-flex items-center gap-1.5 rounded-xl bg-brand-500 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-600"
        >
          <Copy className="h-4 w-4" /> Copy Share Link
        </button>
      </div>

      {(group.allergen_union.length > 0 || group.strictest_diet !== "nonveg") && (
        <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
          <span>
            <strong>Group Safety Summary:</strong> Strictest diet: <span className="uppercase font-semibold">{group.strictest_diet}</span>
            {group.allergen_union.length > 0 ? ` · Allergens flagged: ${group.allergen_union.join(", ")}` : ""}
          </span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 space-y-4">
          <div className="grid grid-cols-1 gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-3">
            <input
              type="text"
              value={memberName}
              onChange={(e) => setMemberName(e.target.value)}
              placeholder="Your name (e.g. Rahul)"
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <select
              value={memberDiet}
              onChange={(e) => setMemberDiet(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="veg">Veg</option>
              <option value="jain">Jain</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="nonveg">Non-Veg</option>
            </select>
            <input
              type="text"
              value={memberAllergens}
              onChange={(e) => setMemberAllergens(e.target.value)}
              placeholder="Allergens (e.g. peanut)"
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
          </div>

          <div className="space-y-2.5">
            {(menu?.dishes || []).map((dish) => (
              <div key={dish.id} className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-3.5">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-slate-900">{dish.name}</span>
                    {dish.dietary_type && (
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-600">
                        {dish.dietary_type}
                      </span>
                    )}
                  </div>
                  <p className="text-[11px] text-slate-500">
                    Allergens: {dish.allergens?.length ? dish.allergens.join(", ") : "None listed"}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm font-bold text-slate-900">₹{Number(dish.price).toFixed(2)}</span>
                  <button
                    onClick={() => handleAdd(dish)}
                    disabled={group.status !== "OPEN"}
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-600 disabled:opacity-40"
                  >
                    <Plus className="h-3.5 w-3.5" /> Add
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        <aside className="lg:col-span-5 space-y-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900">Shared Group Cart</h3>
            {group.members.length === 0 ? (
              <p className="mt-4 text-xs text-slate-500">No items yet. Enter your name and add dishes!</p>
            ) : (
              <div className="mt-3 space-y-3">
                {group.members.map((m) => (
                  <div key={m.member_name} className="rounded-xl bg-slate-50 p-3">
                    <div className="flex justify-between text-xs font-bold text-slate-800">
                      <span>{m.member_name}</span>
                      <span>₹{m.subtotal.toFixed(2)}</span>
                    </div>
                    <div className="mt-1.5 space-y-1">
                      {m.items.map((item) => (
                        <div key={item.id} className="flex items-center justify-between text-[11px] text-slate-600">
                          <span>{item.dish_name} × {item.quantity}</span>
                          <span className="flex items-center gap-2">
                            ₹{item.line_total.toFixed(2)}
                            {group.status === "OPEN" && (
                              <button onClick={() => handleRemove(item.id)} className="text-rose-500 hover:text-rose-700">
                                <Trash2 className="h-3 w-3" />
                              </button>
                            )}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}

                <div className="flex justify-between border-t border-slate-200 pt-3 text-sm font-bold text-slate-900">
                  <span>Group Total</span>
                  <span>₹{group.total_amount.toFixed(2)}</span>
                </div>
              </div>
            )}

            {group.is_host && group.status === "OPEN" && group.items.length > 0 && !preview && (
              <button
                onClick={handleCheckout}
                className="mt-4 w-full rounded-xl bg-brand-600 py-2.5 text-xs font-semibold text-white hover:bg-brand-700"
              >
                Merge & Preview Group Order (Host)
              </button>
            )}

            {preview && (
              <div className="mt-4">
                <OrderConfirmationCard
                  preview={preview}
                  onCancel={() => setPreview(null)}
                  onConfirmed={async (order) => {
                    setPreview(null);
                    await refreshOrders(token);
                    onOrderPlaced?.(order);
                  }}
                />
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
