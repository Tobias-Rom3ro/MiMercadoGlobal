#!/bin/bash
ENDPOINT="http://localhost:8000"
TABLE="MiMercadoGlobal"

# Perfil del cliente
aws dynamodb put-item --table-name $TABLE --endpoint-url $ENDPOINT --item '{
  "PK": {"S": "CLI#1"},
  "SK": {"S": "CLIPERFIL#1"},
  "nombreCliente": {"S": "Luis"},
  "correo": {"S": "luis@email.com"},
  "direccion": {"S": "Calle 10 #44-15"}
}'

# Pedido del cliente
aws dynamodb put-item --table-name $TABLE --endpoint-url $ENDPOINT --item '{
  "PK": {"S": "CLI#1"},
  "SK": {"S": "CLIPED#555"},
  "nombreCliente": {"S": "Luis"},
  "estadoPedido": {"S": "Pagado"},
  "fechaPedido": {"S": "2025-12-09"},
  "direccionEnvio": {"S": "Calle 10 #44-15"},
  "total": {"N": "1250"}
}'

# Ítem 1 del pedido
aws dynamodb put-item --table-name $TABLE --endpoint-url $ENDPOINT --item '{
  "PK": {"S": "PED#555"},
  "SK": {"S": "PED-ITEM#1"},
  "cantidadItem": {"N": "1"},
  "precioItem": {"N": "1200"},
  "subtotal": {"N": "1200"}
}'

# Ítem 2 del pedido
aws dynamodb put-item --table-name $TABLE --endpoint-url $ENDPOINT --item '{
  "PK": {"S": "PED#555"},
  "SK": {"S": "PED-ITEM#2"},
  "cantidadItem": {"N": "2"},
  "precioItem": {"N": "25"},
  "subtotal": {"N": "50"}
}'