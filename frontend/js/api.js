const API_BASE = "http://localhost:8080";

async function fetchProfile(clientId) {
  const res = await fetch(`${API_BASE}/users/${clientId}/profile`);
  return res.json();
}

async function fetchOrders(clientId) {
  const res = await fetch(`${API_BASE}/users/${clientId}/orders`);
  return res.json();
}

async function fetchOrderDetail(orderId) {
  const res = await fetch(`${API_BASE}/orders/${orderId}`);
  return res.json();
}