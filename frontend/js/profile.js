const CLIENT_ID = "1";

async function loadProfile() {
  const profileDiv = document.getElementById("profile-data");
  try {
    const res = await fetchProfile(CLIENT_ID);
    const d = res.data;
    const initial = d.nombreCliente ? d.nombreCliente[0].toUpperCase() : "?";
    profileDiv.innerHTML = `
      <div class="source-tag ${res.source === 'cache' ? 'cache' : 'dynamodb'}">
        ${res.source === 'cache' ? '⚡ Cache' : '🗄️ DynamoDB'}
      </div>
      <div class="profile-avatar-area">
        <div class="avatar">${initial}</div>
        <div>
          <div class="profile-name">${d.nombreCliente}</div>
          <div class="profile-email">${d.correo}</div>
        </div>
      </div>
      <div class="profile-fields">
        <div class="profile-field">
          <span class="profile-label">Dirección</span>
          <span class="profile-value">📍 ${d.direccion}</span>
        </div>
      </div>
    `;
  } catch (e) {
    profileDiv.innerHTML = `<div class="state-msg"><div class="icon">❌</div>Error al cargar el perfil.</div>`;
  }
}

async function loadOrders() {
  const tbody = document.getElementById("orders-list");
  try {
    const res = await fetchOrders(CLIENT_ID);
    const orders = res.data;

    if (!orders || !orders.length) {
      tbody.innerHTML = `<tr><td colspan="4" class="state-msg">No tienes pedidos recientes.</td></tr>`;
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
        <tr onclick="loadOrderDetail('${orderId}', this)">
          <td><span class="badge ${badgeClass}">${icon} ${estado}</span></td>
          <td>${order.fechaPedido || "—"}</td>
          <td>${order.direccionEnvio || "—"}</td>
          <td class="order-total-cell">$${order.total}</td>
        </tr>
      `;
    }).join("");
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="4" class="state-msg">Error al cargar los pedidos.</td></tr>`;
  }
}

async function loadOrderDetail(orderId, row) {
  // Mark selected row
  document.querySelectorAll('.orders-table tbody tr').forEach(r => r.classList.remove('selected'));
  row.classList.add('selected');

  const panel = document.getElementById("detail-panel");
  panel.innerHTML = `
    <div class="card" style="padding:32px; text-align:center;">
      <div style="font-size:32px">⏳</div>
      <div style="color:var(--text3); margin-top:8px; font-size:14px;">Cargando pedido #${orderId}...</div>
    </div>
  `;

  try {
    const res = await fetchOrderDetail(orderId);
    const d = res.data;
    const items = d.items || [];

    const estado = d.estadoPedido || "—";
    const badgeClass = estado.toLowerCase() === "pagado" ? "pagado"
                     : estado.toLowerCase() === "enviado" ? "enviado"
                     : "pendiente";
    const icon = badgeClass === "pagado" ? "✅" : badgeClass === "enviado" ? "🚚" : "🕐";

    const itemEmojis = ["💻","📱","📚","🎧","🖥️","⌨️","🖱️","📷"];

    const itemsRows = items.map((item, i) => {
      const emoji = itemEmojis[i % itemEmojis.length];
      const name = item.nombreProducto || `Producto #${item.SK?.replace('PED-ITEM#','') || i+1}`;
      return `
        <tr>
          <td class="item-name-cell">
            <span class="item-icon">${emoji}</span>
            <span class="item-name-text">${name}</span>
          </td>
          <td>${item.cantidadItem}</td>
          <td>$${item.precioItem}</td>
          <td class="subtotal-cell">$${item.subtotal}</td>
        </tr>
      `;
    }).join("");

    panel.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div class="card-title">
            <div class="card-title-icon teal">🧾</div>
            Detalle del Pedido ORD#${orderId}
          </div>
          <div class="source-tag ${res.source === 'cache' ? 'cache' : 'dynamodb'}" style="margin-bottom:0">
            ${res.source === 'cache' ? '⚡ Cache' : '🗄️ DynamoDB'}
          </div>
        </div>
        <div class="card-body">
          <div style="font-size:13px; font-weight:600; color:var(--text2); margin-bottom:10px; text-transform:uppercase; letter-spacing:0.6px;">Información General</div>
          <div class="order-detail-header" style="margin-bottom:20px;">
            <div class="detail-field">
              <div class="detail-field-label">Pedido</div>
              <div class="detail-field-value">ORD#${orderId}</div>
            </div>
            <div class="detail-field">
              <div class="detail-field-label">Estado</div>
              <div class="detail-field-value"><span class="badge ${badgeClass}">${icon} ${estado}</span></div>
            </div>
            <div class="detail-field">
              <div class="detail-field-label">Fecha</div>
              <div class="detail-field-value">📅 ${d.fechaPedido || "—"}</div>
            </div>
            <div class="detail-field">
              <div class="detail-field-label">Dirección de Envío</div>
              <div class="detail-field-value">📍 ${d.direccionEnvio || "—"}</div>
            </div>
          </div>

          <div style="font-size:13px; font-weight:600; color:var(--text2); margin-bottom:10px; text-transform:uppercase; letter-spacing:0.6px;">Ítems del Pedido</div>
          <div style="overflow-x:auto; border-radius:var(--radius-sm); border:1px solid var(--border);">
            <table class="items-table">
              <thead>
                <tr>
                  <th>Producto</th>
                  <th>Cantidad</th>
                  <th>Precio Unitario</th>
                  <th>Subtotal</th>
                </tr>
              </thead>
              <tbody>
                ${itemsRows || `<tr><td colspan="4" class="state-msg">Sin ítems registrados.</td></tr>`}
                <tr class="total-row">
                  <td colspan="3" style="text-align:right; padding-right:20px; color:var(--text2);">Total del Pedido</td>
                  <td style="color:var(--accent); font-size:16px;">$${d.total || "—"}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  } catch (e) {
    panel.innerHTML = `
      <div class="card" style="padding:32px; text-align:center;">
        <div style="font-size:32px">❌</div>
        <div style="color:var(--text3); margin-top:8px; font-size:14px;">Error al cargar el pedido #${orderId}</div>
      </div>
    `;
  }
}

loadProfile();
loadOrders();
