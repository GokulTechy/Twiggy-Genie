import React from "react";
import { ArrowRight, PackageCheck, XCircle } from "lucide-react";
import { api } from "../services/api.js";
import { useApp } from "../context/AppContext.jsx";

export function OrderTrackingPanel() {
  const { token, orders, refreshOrders, showToast } = useApp();

  const handleCancel = async (orderId) => {
    try {
      await api.cancelOrder(orderId, token);
      await refreshOrders(token);
      showToast(`Cancelled ${orderId}`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleAdvance = async (orderId) => {
    try {
      await api.advanceOrder(orderId, token);
      await refreshOrders(token);
      showToast("Simulated next delivery status", "info");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (orders.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
        <PackageCheck className="mx-auto h-10 w-10 text-slate-300" />
        <h3 className="mt-3 text-base font-semibold text-slate-800">No orders yet</h3>
        <p className="mt-1 text-xs text-slate-500">Add dishes, preview your order, and confirm to track it here.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {orders.map((order) => {
        const currentIdx = order.status_flow.indexOf(order.status);
        return (
          <div key={order.order_id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <p className="text-xs font-mono text-slate-500">{order.order_id}</p>
                <h3 className="text-base font-bold text-slate-900">{order.restaurant_name}</h3>
                <p className="text-xs text-slate-600">
                  {order.items.map((i) => `${i.dish_name} × ${i.quantity}`).join(", ")}
                </p>
              </div>
              <div className="text-right">
                <span
                  className={`rounded-full px-2.5 py-1 text-xs font-bold ${
                    order.status === "CANCELLED"
                      ? "bg-rose-50 text-rose-700"
                      : order.status === "DELIVERED"
                      ? "bg-emerald-50 text-emerald-700"
                      : "bg-brand-50 text-brand-700"
                  }`}
                >
                  {order.status}
                </span>
                <p className="mt-1 text-sm font-bold text-slate-900">₹{order.total_amount.toFixed(2)}</p>
              </div>
            </div>

            {order.status !== "CANCELLED" && (
              <div className="mt-4 flex flex-wrap items-center gap-2">
                {order.status_flow.map((step, idx) => (
                  <React.Fragment key={step}>
                    <span
                      className={`rounded-lg px-2 py-1 text-[10px] font-semibold ${
                        idx <= currentIdx ? "bg-brand-500 text-white" : "bg-slate-100 text-slate-400"
                      }`}
                    >
                      {step.replaceAll("_", " ")}
                    </span>
                    {idx < order.status_flow.length - 1 && <ArrowRight className="h-3 w-3 text-slate-300" />}
                  </React.Fragment>
                ))}
              </div>
            )}

            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
              <span className="text-xs text-slate-500">
                ETA: {order.eta_minutes != null ? `${order.eta_minutes} min` : "Unavailable"}
              </span>
              <div className="flex gap-2">
                {order.status !== "CANCELLED" && order.status !== "DELIVERED" && (
                  <button
                    onClick={() => handleAdvance(order.order_id)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Simulate Next Status
                  </button>
                )}
                {order.can_cancel && (
                  <button
                    onClick={() => handleCancel(order.order_id)}
                    className="inline-flex items-center gap-1 rounded-lg bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Cancel
                  </button>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
