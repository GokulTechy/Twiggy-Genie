const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, { method = "GET", body, token } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || data.error || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  health: () => request("/health"),
  getContext: (city) => request(`/api/context${city ? `?city=${encodeURIComponent(city)}` : ""}`),
  createEvalToken: (payload) => request("/api/eval/token", { method: "POST", body: payload }),
  signup: (payload) => request("/api/auth/signup", { method: "POST", body: payload }),
  login: (payload) => request("/api/auth/login", { method: "POST", body: payload }),
  updateMe: (payload, token) => request("/api/me", { method: "PUT", body: payload, token }),
  getMe: (token) => request("/api/me", { token }),
  getCities: () => request("/api/restaurants/cities"),
  searchRestaurants: (params, token) => {
    const qs = new URLSearchParams();
    Object.entries(params || {}).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "" && v !== false) qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request(`/api/restaurants${suffix}`, { token });
  },
  getMenu: (restaurantId, token, includeRestricted = true) =>
    request(`/api/restaurants/${encodeURIComponent(restaurantId)}/menu?include_restricted=${includeRestricted}`, { token }),
  getCart: (token) => request("/api/cart", { token }),
  addToCart: (dishId, quantity, token) =>
    request("/api/cart/items", { method: "POST", body: { dish_id: dishId, quantity }, token }),
  updateCartItem: (dishId, quantity, token) =>
    request(`/api/cart/items/${encodeURIComponent(dishId)}`, { method: "PATCH", body: { quantity }, token }),
  clearCart: (token) => request("/api/cart", { method: "DELETE", token }),
  previewOrder: (token) => request("/api/orders/preview", { method: "POST", token }),
  placeOrder: (payload, token) => request("/api/orders", { method: "POST", body: payload, token }),
  listOrders: (token) => request("/api/orders", { token }),
  trackOrder: (orderId, token) => request(`/api/orders/${encodeURIComponent(orderId)}`, { token }),
  cancelOrder: (orderId, token) => request(`/api/orders/${encodeURIComponent(orderId)}/cancel`, { method: "POST", token }),
  advanceOrder: (orderId, token) => request(`/api/orders/${encodeURIComponent(orderId)}/simulate-next`, { method: "POST", token }),
  createGroup: (restaurantId, token) => request("/api/groups", { method: "POST", body: { restaurant_id: restaurantId }, token }),
  getGroup: (joinCode, token) => request(`/api/groups/${encodeURIComponent(joinCode)}`, { token }),
  addGroupItem: (joinCode, payload) => request(`/api/groups/${encodeURIComponent(joinCode)}/items`, { method: "POST", body: payload }),
  removeGroupItem: (joinCode, itemId) => request(`/api/groups/${encodeURIComponent(joinCode)}/items/${itemId}`, { method: "DELETE" }),
  checkoutGroup: (joinCode, token) => request(`/api/groups/${encodeURIComponent(joinCode)}/checkout`, { method: "POST", token }),
  chat: (message, history, token) => request("/api/chat", { method: "POST", body: { message, history }, token }),
};
