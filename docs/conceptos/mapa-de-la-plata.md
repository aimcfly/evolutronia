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

Cómo se haría: una función pura en `domain/` que agrupa ingresos, reparto y movimientos en nodos y tramos con porcentajes, y una pantalla que reemplaza la de inicio.

Detalle: [ideas.md](../ideas.md).
