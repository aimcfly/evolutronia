---
tipo: concepto
estado: propuesta
actualizado: 2026-11-28
tags: [transparencia, ui, propuesta]
---

# Mapa de la plata

> **Propuesta de James (28-nov), pendiente de aprobar por el equipo.**

Un diagrama de flujo que muestra, en porcentajes, toda la vida de la plata del mes.

![Boceto del mapa de la plata](../img/mapa-de-la-plata.png)

Esquema de los datos:

```mermaid
flowchart LR
    P[PayPal 40 %] --> S((Ingresos del mes))
    C[Cliente de Chile 35 %] --> S
    W[Wise 25 %] --> S
    S --> AL[Alquiler 33 %]
    S --> IM[Impuestos 15 %]
    S --> EM[Emergencia 10 %]
    S --> CU[Cupo del agente 10 %]
    S --> LI[Libre 32 %]
    CU --> CO[Compras del agente 38 % del cupo]
    CU --> QU[Queda 62 % del cupo]
```

- **Izquierda:** de dónde entró la plata.
- **Centro:** a qué [alcancía](alcancias.md) fue, según el [reparto de ingresos](reparto-de-ingresos.md).
- **Derecha:** en qué se gastó, incluidas las compras del agente con su [cupo](cupo-del-agente.md).
- **Lo que nadie más tiene:** cada tramo lleva el color de **quién lo movió**: la persona, el agente con su aprobación o el agente con autorización previa. Al tocarlo se ve la explicación.

Es el primer escalón de la escalera de confianza (ver, ordenar, delegar) y la forma más directa de mostrar la transparencia que pide el reto.

Cómo está hecho: `domain/mapa.py`, función `mapa_de_la_plata(entradas, asignado, gastos)`. Devuelve `Mapa(total, tramos)`; cada `Tramo` trae `origen`, `destino`, `monto` (centavos), `porcentaje` del origen (con un decimal, solo para mostrar) y `actor`, que es el color:

| `actor` | Color en la pantalla |
|---|---|
| `PERSONA` (entradas) y `REPARTO` | azul |
| `AGENTE_CON_APROBACION` | naranja |
| `AGENTE_AUTORIZACION_PREVIA` | verde agua |
| `SIN_MOVER` (libre y «sin usar») | gris |

Cada nivel suma exactamente lo que entra. La pantalla (Chiara) lo dibuja con d3-sankey, como el boceto.

Detalle: [ideas.md](../ideas.md).
