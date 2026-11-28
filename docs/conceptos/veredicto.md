---
tipo: concepto
estado: vigente
actualizado: 2026-11-28
tags: [motor, control-humano]
---

# Veredicto

La salida del [embudo de compra](embudo-de-compra.md). Lo calcula siempre el código, nunca un modelo.

| Veredicto | Cuándo |
|---|---|
| **Ejecutar** | Solo si la persona activó la autorización previa, el monto está bajo su tope, la coincidencia supera el umbral, el mes aguanta y todo lo verificó el código |
| **Pedir aprobación** | El caso normal. También siempre que [Jev](jev.md) intervino o dudó. Sigue con la [aprobación con código](aprobacion-con-codigo.md) |
| **Rechazar** | No hay [cupo](cupo-del-agente.md) o ningún producto pasa los filtros duros |

Ante la duda, pedir aprobación. Nunca ejecutar.

Detalle: [motor-decisiones.md](../motor-decisiones.md).
