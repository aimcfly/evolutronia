---
tipo: concepto
estado: propuesta
actualizado: 2026-11-28
tags: [ventas, dropshipping, cobros, propuesta]
---

# Skill de ventas

> **Propuesta de James tras la reunión con el asesor (28-nov).** Un solo agente con dos skills: la de [compras](embudo-de-compra.md) y esta.

## En una frase

Cualquier persona vende por internet productos de una plataforma de dropshipping (por ejemplo Dropi), **sin inventario**, en los países donde están esa plataforma y Belo, y **cobra todo con Belo**: pago anticipado, menos comisión y una sola billetera en vez de una pasarela por país.

## Por qué ahora

- Quien vende por dropshipping en varios países necesita una pasarela por país. Las pasarelas cobran caro (Mercado Pago, link de pago: Colombia 3,29 % + IVA, México 3,49 % + MXN 4 + IVA, con el dinero al instante) y no funcionan en todas partes.
- El dropshipping en Latinoamérica vive de la **contraentrega**: el vendedor despacha sin saber si le van a pagar. Si el cliente rechaza el paquete, pierde el envío.
- Belo se define como la billetera para «emprendedores que necesitan cobrar del exterior» y ya publica APIs de cobros, pagos, conversión, tarjetas y webhooks ([belo.md](../belo.md)).

## Dónde se puede (Dropi y Belo)

Los dos están en **9 de los 11 países de Dropi en Latinoamérica**: Colombia, México, Argentina, Chile, Perú, Ecuador, Panamá, Paraguay y Venezuela. Solo Dropi: Guatemala, Costa Rica y 11 países de Europa. Solo Belo: Bolivia, Brasil, Uruguay y República Dominicana. Fuente: selector de país de dropi.co/registrate y el centro de ayuda de Belo (28-nov).

## Qué gana cada uno

| Para quién | Qué gana |
|---|---|
| **Vendedor** | Vende sin comprar inventario. Cobra en 9 países con una sola billetera. Paga menos comisión. Gana por referidos cuando un comprador descarga Belo para pagarle. El agente avisa cada venta y gestiona el despacho |
| **Comprador** | Paga menos si paga con Belo. Recibe los beneficios de Belo al abrir la cuenta. Su pedido sale solo con el pago confirmado |
| **Belo** | Una base nueva y grande de clientes: los vendedores de dropshipping y cada comprador que llega por un link. Cada usuario nuevo entra con una transacción real, no solo una descarga. Más volumen en las APIs que ya publica |
| **Dropi** (alianza, visión) | Pedidos pagados por adelantado: menos rechazos y devoluciones que en la contraentrega |

## Pago anticipado, no contraentrega

Con Belo la plata llega **antes** de despachar. Es la misma regla del motor: sin pago confirmado no hay despacho. El descuento por pagar con Belo es el incentivo para que el comprador acepte pagar antes. Frase del pitch: «convertimos la contraentrega en pago anticipado sin perder la venta».

## La página de venta

Cada producto tiene una página con dos precios y la invitación a Belo:

```
┌──────────────────────────────────────────┐
│  Audífonos inalámbricos X                │
│  [foto]                                  │
│                                          │
│  Otro medio de pago ........ US$ 52,00   │
│  Paga con Belo ............. US$ 49,40   │
│  Ahorras US$ 2,60                        │
│                                          │
│  [ Pagar con Belo ]   [ Otro medio ]     │
│                                          │
│  ¿No tienes Belo? Descárgala y además:   │
│  · cuenta en dólares                     │
│  · pagos con Pix y QR                    │
│  · rendimientos sobre tu saldo           │
│  Pago seguro · Belo simulado             │
└──────────────────────────────────────────┘
```

- El otro medio se mantiene: no se pierde la venta de quien no quiere descargar nada.
- **Prueba real del 28-nov:** el link de pago de Belo en pesos se paga desde una página web con el banco del comprador, sin instalar Belo ([belo.md](../belo.md#prueba-real-del-link-de-pago-28-nov)). Descargar Belo es una ventaja, no un requisito.
- El descuento es un **descuento por pagar con Belo**, nunca un recargo al otro medio (en algunos países el recargo por medio de pago está regulado).
- El link de pago es también el **link de referido** del vendedor.
- Alcance: en la demo, el agente arma la página a partir del producto con una sola plantilla. Un constructor de tiendas, Shopify o un botón para cualquier sitio quedan en el pitch como visión.

## Cómo funciona una venta

```mermaid
sequenceDiagram
    participant V as Vendedor
    participant A as Agente (skill ventas)
    participant C as Comprador
    participant B as Belo (simulado)
    participant D as Dropi (simulado)
    V->>A: «vende este producto»
    A->>B: crea link de pago (precio Belo y precio normal)
    A-->>V: página de venta lista
    C->>B: paga con Belo
    B-->>A: webhook firmado: pago recibido
    A->>A: valida firma, monto y pedido (código)
    A->>D: paga el costo del producto y pide el despacho
    D-->>A: pedido en camino
    A-->>V: «vendiste, ganaste X, va en camino»
    A->>A: la ganancia entra como ingreso → reparto en alcancías
```

## Reglas que no se negocian

1. Sin pago confirmado por un webhook con firma válida no hay despacho. Un comprobante que mande el comprador no cuenta.
2. El agente nunca le paga a la plataforma más que el costo pactado del producto, y solo desde la plata de esa venta.
3. Un pago se procesa una sola vez (clave de idempotencia por pedido).
4. Todo queda en el historial con su explicación, como las compras.

## Cómo lo decide el motor

`domain/ventas.py`:

- `firma_valida(cuerpo, firma, secreto)`: HMAC-SHA256 del aviso, comparado en tiempo constante. Sin secreto configurado, nunca es válida.
- `decidir_despacho(pedido, aviso, firma_ok=..., referencias_procesadas=...)`: despacha solo si todo cuadra. Devuelve el pago al proveedor y la ganancia.

| Código | Cuándo | Despacha |
|---|---|---|
| `PAGO_CONFIRMADO` | firma válida, pedido correcto, monto suficiente | sí |
| `PAGO_MAYOR_AL_PRECIO` | pagaron de más (se informa) | sí |
| `FIRMA_INVALIDA` | el aviso no viene firmado por Belo | no |
| `PEDIDO_DISTINTO` | el pago es de otro pedido | no |
| `MONTO_INSUFICIENTE` | pagaron menos que el precio | no |
| `MONEDA_DISTINTA` | pagaron en otra moneda | no |
| `COSTO_SUPERA_COBRO` | el proveedor cobra más de lo que se cobró | no |
| `PEDIDO_YA_DESPACHADO` | el pedido ya salió | no |
| `PAGO_YA_PROCESADO` | el mismo pago llegó dos veces (no se repite nada) | no |

## Cómo se conecta con lo que ya tenemos

- La ganancia de cada venta es un **ingreso** y pasa por el [reparto de ingresos](reparto-de-ingresos.md).
- Pagarle a Dropi el costo es una **compra** con las reglas del agente: tope por pedido y, si el vendedor lo pide, aprobación.
- Cada venta aparece en el [mapa de la plata](mapa-de-la-plata.md) como una entrada más.

Ciclo completo: **venta → ingreso → reparto → cupo → compra → historial**.

## Qué se simula en la demo

Todo, como si ya estuviéramos conectados, y con el rótulo «Belo simulado» a la vista:

- link de pago y pago con Belo;
- webhook firmado de pago recibido;
- tienda tipo Dropi con un catálogo pequeño y su orden de despacho.

Conectarlo de verdad es cambiar adaptadores ([arquitectura.md](../arquitectura.md)).

## Datos por confirmar antes del pitch

| Dato | Lo que sabemos hoy | Mientras tanto decimos |
|---|---|---|
| Comisión de Belo para un comercio | Entre usuarios por $belotag es gratis, según una guía de terceros; ACH desde EE. UU. 2 % (mín. 5 USDC), también de terceros | «menos comisión», sin cifra de Belo |
| Programa de referidos | El centro de ayuda dice que quien invita puede ganar hasta 10.000 USDT al mes si sus invitados usan la app. Hubo una promoción con premio para los dos | «el vendedor gana por traer usuarios» |
| Beneficios para el comprador | Cuenta en dólares, Pix y QR, rendimientos de 3–4 % anual sobre stablecoins según prensa. El cashback de la tarjeta se recortó en 2026 | sin prometer cashback |
| Cómo cobra Dropi el costo en pago anticipado | Sin dato | lo simulamos como un pago al proveedor |
| Tamaño de la base de Dropi | Sin dato | sin cifra |

Fuentes: [belo.md](../belo.md) (sección «Cobros, comisiones y APIs»).
