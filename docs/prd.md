---
tipo: prd
estado: vigente
actualizado: 2026-11-28
tags: [producto]
---

# PRD — El agente que ordena tu plata y compra sin poder pasarse

Reto Belo «Banca agéntica», Hackathon 30X. Equipo Evolutronia. De dónde sale cada parte: [`ideas.md`](ideas.md).

## El problema

Quien cobra distinto cada mes y desde varios países (freelancers, independientes, quienes venden por internet, pequeños negocios) vive dos problemas pegados:

1. **Cada pago que entra hay que repartirlo a mano**: alquiler, impuestos, un colchón, lo del negocio. En un mes malo no alcanza para todo y no hay un orden claro de qué se cubre primero.
2. **Delegar una compra a un agente de IA es todo o nada**: o le das acceso a tu plata, o hace la investigación y terminas pagando tú a mano.

## La idea

Un agente que acompaña la plata en todo su recorrido dentro de Belo, siempre con reglas de la persona, su aprobación y una explicación:

1. **Entra un ingreso** → el agente propone cómo repartirlo en alcancías, por orden de prioridad.
2. **Una de esas alcancías es el cupo del agente**: una subcuenta con, por ejemplo, US$100.
3. **El agente compra con ese cupo**: busca, compara contra los requisitos y propone. No puede gastar más de lo que hay en su alcancía ni salirse de las reglas.
4. **Todo queda explicado**, y lo que ya compraste mejora las siguientes recomendaciones.

El cupo no es una promesa del modelo: es un saldo real, separado, que se agota.

## Para quién

- Freelancers e independientes con ingresos variables.
- Personas que venden a clientes de otros países y cobran en varias monedas, incluidos quienes venden por dropshipping sin inventario.
- Pequeños negocios que compran insumos de forma repetida (el ejemplo del equipo: componentes electrónicos).

## Qué hace (MVP)

### A. Repartir cada ingreso

- La persona define su **plan de reparto**: una lista ordenada de alcancías, cada una con un monto fijo (alquiler: US$250) o un porcentaje del ingreso (impuestos: 15 %). El orden es la prioridad.
- Cuando entra un ingreso, el agente arma la **propuesta**: cuánto va a cada alcancía y cuánto queda libre. Si no alcanza, cubre de arriba hacia abajo y dice qué quedó corto.
- La persona **aprueba** con su código. Solo entonces se mueve la plata.

### B. Comprar con cupo

- **Reglas del agente**: tope por compra, categorías permitidas, marcas vetadas, coincidencia mínima exigida, y si puede comprar solo (con qué tope) o siempre pide permiso.
- **Pedir una compra**: «necesito un cargador de 65 W USB-C, máximo US$40».
- **Motor de decisiones**: descarta lo que rompe las reglas, puntúa cada producto contra los requisitos (0–100 %), tiene en cuenta lo que la persona ya compró y revisa cómo va el mes. Detalle en [`motor-decisiones.md`](motor-decisiones.md).
- **Veredicto**:
  - *Ejecutar*: solo si la persona activó el modo automático, el monto está bajo su tope y la coincidencia supera el umbral.
  - *Pedir aprobación*: el caso por defecto. Código que vence a los 15 minutos.
  - *Rechazar*: no hay cupo o nada cumple las reglas.

### C. Vender (skill de ventas, propuesta)

- El vendedor elige un producto de una plataforma de dropshipping (ejemplo: Dropi) y el agente arma una página de venta con link de pago de Belo: precio con Belo y precio con otro medio.
- El comprador paga por adelantado. El agente valida el pago (webhook firmado), le paga a la plataforma el costo del producto, pide el despacho y avisa al vendedor.
- La ganancia entra como ingreso y pasa por el reparto (A); pagar el costo es una compra con las reglas del agente (B).
- Detalle, beneficios para cada parte y datos por confirmar: [`conceptos/skill-ventas.md`](conceptos/skill-ventas.md).

### D. Explicar

Cada movimiento (reparto, compra o venta) queda en el historial con qué se hizo, por qué y con cuánta plata, en lenguaje simple.

## Cómo cumple el reto

| El reto exige | Cómo lo cumplimos |
|---|---|
| Un agente que paga, ahorra o invierte por la persona | Ahorra (reparto en alcancías) y paga (compras con cupo) |
| Reglas claras: límites y presupuesto definidos por la persona | Plan de reparto + cupo en alcancía + reglas del agente; todo se valida en código |
| Control humano en operaciones importantes | Aprobación con código por defecto; el modo automático es opcional y con tope |
| Transparencia: qué hizo, por qué, con cuánta plata | Historial explicado y las razones de cada paso del motor |
| Usa el MCP/API de Belo o datos simulados | Belo simulado que imita saldos, alcancías, transferencias y aprobación; adaptador MCP real intercambiable |
| Sin datos reales de usuarios | Usuario y catálogo de demostración |

## Qué no hace (por ahora)

- Compras reales en comercios: el catálogo y el pago son simulados.
- Varios comercios, varios agentes por persona, login real.
- Conversión entre monedas y compras recurrentes: son los primeros extras.
- Cobros y despachos reales: la página de venta, el link de pago, el webhook y la plataforma de dropshipping son simulados. Shopify, un constructor de tiendas y la alianza con Dropi son visión.
- WhatsApp: en la demo el agente se usa desde el chat de la app.

## Qué sería un fracaso aunque «funcione»

- Que el agente pueda gastar un centavo por encima del cupo o del tope.
- Que mueva plata sin aprobación fuera del modo automático, o sin dejar explicación.
- Que la demo dependa de una clave o de la red para completar una operación.

## Demo

La historia completa está al final de [`ideas.md`](ideas.md): entra un pago, se reparte, el agente compra con su cupo, y un mes malo muestra que el cupo manda.
