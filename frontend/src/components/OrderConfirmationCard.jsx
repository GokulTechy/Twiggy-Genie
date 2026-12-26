import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, Clock, ShieldCheck } from "lucide-react";
import { api } from "../services/api.js";
import { useApp } from "../context/AppContext.jsx";

export function OrderConfirmationCard({ preview, onConfirmed, onCancel }) {
  const { token, profile, refreshCart, refreshOrders, showToast } = useApp();
  const [hvChecked, setHvChecked] = useState(false);
  const [address, setAddress] = useState(profile?.address || "");
  const [addressError, setAddressError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (!preview) return null;

  const needsHv = Boolean(preview.requires_high_value_confirmation);
  const trimmedAddress = address.trim();

  const handleConfirm = async () => {
    if (!trimmedAddress) {
      setAddressError("Please enter a delivery address to place your order.");
      showToast("Delivery address is required.", "error");
      return;
    }
    setAddressError("");
    setSubmitting(true);
    try {
      const order = await api.placeOrder(
        {
          confirmation_id: preview.confirmation_id,
          high_value_confirmed: needsHv ? hvChecked : false,
          delivery_address: trimmedAddress,
        },
        token
      );
      await Promise.all([refreshCart(token), refreshOrders(token)]);
      showToast(`Order ${order.order_id} placed!`, "success");
      onConfirmed(order);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="rounded-xl border border-brand-200 bg-brand-50/50 p-4">
      <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
        <ShieldCheck className="h-4 w-4 text-brand-600" />
        Confirm Your Order — {preview.restaurant_name}
      </div>

      <div className="mt-2 space-y-1 text-xs text-slate-700">
        {preview.items.map((item) => (
          <div key={item.dish_id} className="flex justify-between">
            <span>
              {item.dish_name} × {item.quantity}
            </span>
            <span>₹{item.line_total.toFixed(2)}</span>
          </div>
        ))}
        <div className="flex justify-between border-t border-brand-200 pt-1.5 font-bold text-slate-900">
          <span>Total</span>
          <span>₹{preview.total_amount.toFixed(2)}</span>
        </div>
      </div>

      <p className="mt-2 flex items-center gap-1.5 text-[11px] text-slate-600">
        <Clock className="h-3.5 w-3.5" />
        ETA: {preview.eta_minutes != null ? `${preview.eta_minutes} min` : "Unavailable"} · {preview.eta_note}
      </p>

      <div className="mt-3">
        <label htmlFor="order-delivery-address" className="block text-[11px] font-bold text-slate-700">
          Delivery Address <span className="text-rose-600">*</span>
        </label>
        <input
          id="order-delivery-address"
          name="delivery_address"
          type="text"
          required
          value={address}
          onChange={(e) => {
            setAddress(e.target.value);
            if (addressError) setAddressError("");
          }}
          placeholder="Enter full delivery address (required)"
          className={`mt-1 w-full rounded-lg border bg-white px-3 py-1.5 text-xs focus:outline-none ${
            addressError ? "border-rose-500 focus:border-rose-500" : "border-slate-300 focus:border-brand-500"
          }`}
        />
        {addressError && (
          <p className="mt-1 text-[11px] font-medium text-rose-600">{addressError}</p>
        )}
      </div>

      {needsHv && (
        <label className="mt-3 flex items-start gap-2 rounded-lg border border-amber-300 bg-amber-50 p-2.5 text-xs text-amber-900">
          <input
            type="checkbox"
            checked={hvChecked}
            onChange={(e) => setHvChecked(e.target.checked)}
            className="mt-0.5"
          />
          <span>
            <AlertTriangle className="mr-1 inline h-3.5 w-3.5 text-amber-600" />
            <strong>High-value order (&gt; ₹2,000):</strong> I explicitly confirm placing this ₹
            {preview.total_amount.toFixed(2)} order.
          </span>
        </label>
      )}

      <div className="mt-3 flex gap-2">
        <button
          onClick={handleConfirm}
          disabled={submitting || !trimmedAddress || (needsHv && !hvChecked)}
          className="flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-brand-600 py-2 text-xs font-semibold text-white hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <CheckCircle2 className="h-4 w-4" />
          {submitting ? "Placing..." : "Confirm & Place Order"}
        </button>
        <button
          onClick={onCancel}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          Cancel
        </button>
      </div>
    </div>
  );
}
