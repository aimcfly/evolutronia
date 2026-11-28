---
tipo: concepto
estado: vigente
actualizado: 2026-11-28
tags: [belo, dinero]
---

# Alcancías

Cuentas separadas dentro de Belo, cada una con su saldo. Belo ya las ofrece, y su MCP permite consultarlas y moverles plata.

En Evolutronia cada destino de la plata es una alcancía: alquiler, impuestos, emergencia y el [cupo del agente](cupo-del-agente.md). El [reparto de ingresos](reparto-de-ingresos.md) las llena en orden de prioridad.

En el código, la del agente se llama `agente:<id>`; el puerto `BeloGateway` las mueve con `mover_a_alcancia`.

Detalle: [belo.md](../belo.md), [arquitectura.md](../arquitectura.md).
