const CLIENT_ID = "1";

async function loadAllOrders() {
  const tbody = document.getElementById("orders-container");
  try {
    const res = await fetchOrders(CLIENT_ID);
    const orders = res.data;

    if (!orders || !orders.length) {
      tbody.innerHTML = `<tr><td colspan="6" class="state-msg"><div class="icon">📭</div>No tienes pedidos registrados.</td></tr>`;
      return;
    }

    tbody.innerHTML = orders.map(order => {
      const orderId = order.SK.replace("CLIPED#", "");
      const estado = order.estadoPedido || "—";
      const badgeClass = estado.toLowerCase() === "pagado" ? "pagado"
                       : estado.toLowerCase() === "enviado" ? "enviado"
                       : "pendiente";
      const icon = badgeClass === "pagado" ? "✅" : badgeClass === "enviado" ? "🚚" : "🕐";

      return `
        <tr>
          <td><a class="order-id-link" href="order_detail.html?id=${orderId}">ORD#${orderId}</a></td>
          <td><span class="badge ${badgeClass}">${icon} ${estado}</span></td>
          <td>${order.fechaPedido || "—"}</td>
          <td>${order.direccionEnvio || "—"}</td>
          <td class="order-total-cell">$${order.total}</td>
          <td><a href="order_detail.html?id=${orderId}" class="back-link" style="margin-bottom:0; padding:6px 12px; font-size:12px;">Ver detalle →</a></td>
        </tr>
      `;
    }).join("");
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="6" class="state-msg"><div class="icon">❌</div>Error al cargar los pedidos.</td></tr>`;
  }
}

loadAllOrders();
