const API_BASE = "http://1920cd8d.execute-api.localhost:4566";


async function apiFetch(path, options = {}) {
  return fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Host": `${API_ID}.execute-api.localhost`,
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
}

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