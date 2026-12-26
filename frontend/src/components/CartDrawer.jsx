import React, { useState } from "react";
import { Minus, Plus, Trash2, X } from "lucide-react";
import { api } from "../services/api.js";
import { useApp } from "../context/AppContext.jsx";
import { OrderConfirmationCard } from "./OrderConfirmationCard.jsx";

export function CartDrawer({ open, onClose, onOrderPlaced }) {
  const { token, cart, preview, setPreview, refreshCart, showToast } = useApp();
  const [loadingPreview, setLoadingPreview] = useState(false);

  if (!open) return null;

  const updateQty = async (dishId, qty) => {
    try {
      await api.updateCartItem(dishId, qty, token);
      setPreview(null);
      await refreshCart(token);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleClearCart = async () => {
    try {
      await api.clearCart(token);
      setPreview(null);
      await refreshCart(token);
      showToast("Cart cleared!", "info");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handlePreview = async () => {
    setLoadingPreview(true);
    try {
      const p = await api.previewOrder(token);
      setPreview(p);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoadingPreview(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40">
      <div className="flex h-full w-full max-w-md flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Your Cart</h2>
            {cart.restaurant_name && <p className="text-xs text-slate-500">{cart.restaurant_name}</p>}
          </div>
          <button onClick={onClose} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {cart.items.length === 0 ? (
            <p className="py-12 text-center text-sm text-slate-500">Your cart is empty.</p>
          ) : (
            <>
              <div className="space-y-2.5">
                {cart.items.map((item) => (
                  <div key={item.dish_id} className="flex items-center justify-between rounded-xl border border-slate-200 p-3">
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{item.dish_name}</p>
                      <p className="text-xs text-slate-500">₹{item.unit_price.toFixed(2)} each</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => updateQty(item.dish_id, item.quantity - 1)}
                        className="rounded-md border border-slate-200 p-1 hover:bg-slate-50"
                      >
                        {item.quantity === 1 ? <Trash2 className="h-3.5 w-3.5 text-rose-500" /> : <Minus className="h-3.5 w-3.5" />}
                      </button>
                      <span className="w-5 text-center text-xs font-bold">{item.quantity}</span>
                      <button
                        onClick={() => updateQty(item.dish_id, item.quantity + 1)}
                        className="rounded-md border border-slate-200 p-1 hover:bg-slate-50"
                      >
                        <Plus className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>

              <div className="space-y-1 rounded-xl bg-slate-50 p-4 text-xs">
                <div className="flex justify-between text-slate-600">
                  <span>Subtotal</span>
                  <span>₹{cart.subtotal.toFixed(2)}</span>
                </div>
                <div className="flex justify-between text-slate-600">
                  <span>Delivery Fee</span>
                  <span>₹{cart.delivery_fee.toFixed(2)}</span>
                </div>
                <div className="flex justify-between border-t border-slate-200 pt-2 text-sm font-bold text-slate-900">
                  <span>Total</span>
                  <span>₹{cart.total_amount.toFixed(2)}</span>
                </div>
              </div>

              {!preview ? (
                <div className="space-y-2">
                  <button
                    onClick={handlePreview}
                    disabled={loadingPreview}
                    className="w-full rounded-xl bg-slate-900 py-2.5 text-sm font-semibold text-white hover:bg-brand-600 disabled:opacity-60"
                  >
                    {loadingPreview ? "Generating order preview..." : "Preview Order"}
                  </button>
                  <button
                    onClick={handleClearCart}
                    className="w-full rounded-xl border border-slate-200 bg-white py-2 text-xs font-medium text-rose-600 hover:bg-rose-50"
                  >
                    Clear Cart
                  </button>
                </div>
              ) : (
                <OrderConfirmationCard
                  preview={preview}
                  onCancel={() => setPreview(null)}
                  onConfirmed={(order) => {
                    setPreview(null);
                    onClose();
                    onOrderPlaced?.(order);
                  }}
                />
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
