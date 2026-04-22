const params = new URLSearchParams(window.location.search);
const ORDER_ID = params.get("id") || "555";

document.getElementById("breadcrumb-id").textContent = `ORD#${ORDER_ID}`;
document.getElementById("page-title").textContent = `Detalle del Pedido ORD#${ORDER_ID}`;

async function loadOrderDetail() {
  const container = document.getElementById("order-detail-container");
  try {
    const res = await fetchOrderDetail(ORDER_ID);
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

    container.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div class="card-title">
            <div class="card-title-icon teal">🧾</div>
            ORD#${ORDER_ID}
          </div>
          <div class="source-tag ${res.source === 'cache' ? 'cache' : 'dynamodb'}" style="margin-bottom:0">
            ${res.source === 'cache' ? '⚡ Cache' : '🗄️ DynamoDB'}
          </div>
        </div>
        <div class="card-body">

          <div style="font-size:13px; font-weight:600; color:var(--text2); margin-bottom:10px; text-transform:uppercase; letter-spacing:0.6px;">Información General</div>
          <div class="order-detail-header" style="margin-bottom:24px;">
            <div class="detail-field">
              <div class="detail-field-label">Estado</div>
              <div class="detail-field-value"><span class="badge ${badgeClass}">${icon} ${estado}</span></div>
            </div>
            <div class="detail-field">
              <div class="detail-field-label">Fecha del Pedido</div>
              <div class="detail-field-value">📅 ${d.fechaPedido || "—"}</div>
            </div>
            <div class="detail-field">
              <div class="detail-field-label">Dirección de Envío</div>
              <div class="detail-field-value">📍 ${d.direccionEnvio || "—"}</div>
            </div>
            <div class="detail-field">
              <div class="detail-field-label">Total</div>
              <div class="detail-field-value" style="color:var(--accent); font-size:18px;">$${d.total || "—"}</div>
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
  } catch(e) {
    container.innerHTML = `
      <div class="card" style="padding:48px; text-align:center;">
        <div style="font-size:40px">❌</div>
        <div style="color:var(--text3); margin-top:12px;">No se pudo cargar el pedido ORD#${ORDER_ID}</div>
      </div>
    `;
  }
}

loadOrderDetail();
