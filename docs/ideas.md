---
tipo: idea
estado: vigente
actualizado: 2026-11-28
tags: [producto, pitch]
---

# De las ideas de la reunión al producto

En la reunión del 28-nov salieron varias ideas. No compiten: son etapas del mismo recorrido de la plata. Este documento dice dónde quedó cada una.

## El problema de fondo

Belo resuelve **el cobro**: que la plata llegue del exterior rápido y en dólares digitales. Lo que nadie le resuelve a un freelancer es **lo que pasa después**: la plata entra irregular y por varios lados, en los meses buenos se gasta, en los malos no alcanza, y no sabe a dónde se le fue. Una empresa tiene un departamento de finanzas; un freelancer no. Ver [ingresos variables](conceptos/ingresos-variables.md).

La propia Compra automática de Belo pide un monto y una frecuencia fijos: asume un ingreso estable, que es justo lo que esta persona no tiene.

> **Belo te ayuda a cobrar. Nosotros te damos el departamento de finanzas que no tienes:** reparte en proporción a lo que de verdad te entró, compra por ti sin poder pasarse, y te muestra a dónde se fue cada peso y quién lo movió.

## La escalera de confianza

Nadie le entrega su plata a un agente el primer día. El producto se recorre en tres escalones, y cada uno cumple una exigencia del reto:

| Escalón | Qué hace | Exigencia del reto |
|---|---|---|
| 1. **Ver** | [Mapa de la plata](conceptos/mapa-de-la-plata.md): de dónde entra, a dónde va, quién la movió *(propuesta)* | Transparencia |
| 2. **Ordenar** | [Reparto de ingresos](conceptos/reparto-de-ingresos.md) por prioridad en [alcancías](conceptos/alcancias.md) | Reglas claras |
| 3. **Delegar** | El agente compra con su [cupo](conceptos/cupo-del-agente.md) | Control humano |

## El ciclo que las une

```
 ① ENTRA PLATA            ② SE REPARTE               ③ CUPO DEL AGENTE         ④ COMPRA
 ingreso variable,   →    por prioridad, en      →   una alcancía es la    →   con requisitos,
 de varios países         alcancías de Belo           subcuenta del agente      cotización y aprobación
 (vendedor/freelancer)    (impuestos, alquiler,       (tope real: se agota)     │
                          emergencia, compras)                                   ▼
        ▲                                                              ⑤ HISTORIAL explicado
        └──────────── el motor aprende de lo que ya compraste ◄──────────────────┘
```

La pieza que lo hace viable hoy: **Belo ya tiene alcancías**, y su MCP permite consultar saldos, movimientos y alcancías, y transferir y convertir monedas. El «cupo del agente» es una alcancía; el «reparto» son transferencias entre alcancías. No pedimos a Belo que invente nada: ordenamos lo que ya tiene para que un agente lo opere con reglas.

## Dónde quedó cada idea

| Idea | De quién | Dónde queda | Alcance |
|---|---|---|---|
| Agente financiero para ingresos variables: obligaciones, prioridades, impuestos, fondo de emergencia | Chiara | Etapa ②: reparto por prioridad al entrar cada ingreso | **MVP** |
| «Ayudar a tomar y ejecutar decisiones bajo reglas y control humano», sin automatizar todo | Chiara | Principio de todo el producto: el agente propone, la persona aprueba | **MVP** |
| Subcuentas-agente con cupo máximo: el cupo es la seguridad | James | Etapa ③: la alcancía del agente | **MVP** |
| Motor de decisiones tipo sí/no con % de coincidencia; bajo el umbral, alerta al humano | James | Etapa ④: el embudo | **MVP** |
| El «cerebro»: qué compro, qué marcas, a qué precio, qué me funcionó | James | Etapa ⑤→④: el historial suma o resta puntos y aparece en las razones | **MVP** (versión simple) |
| Compras con presupuesto y requisitos; cotización con alternativas; con o sin autorización | Jose | Etapa ④: candidatos comparados, modo aprobación y modo automático con tope | **MVP** |
| Compras de insumos para un negocio (componentes, materiales) | Jose | Caso de la demo: un negocio que compra componentes | **MVP** (datos de demo) |
| Reglas en JSON/Markdown; un solo comercio simulado; tope de US$100 | Chiara | Reglas editables, catálogo simulado | **MVP** |
| Vendedor que cobra en varios países (dropshipping) y sufre con los pagos | James | Etapa ①: es la persona del pitch; sus cobros son los ingresos variables | **Pitch** + ingreso en otra moneda como extra |
| Mirar los problemas que Belo resuelve y no lo obvio: fricción, costos, varias monedas | James | El ángulo del pitch: no es «otro agente de ahorro», es el ciclo completo | **Pitch** |
| Mapa de la plata: cuánto entra, a dónde se va, en porcentajes, como un mapa | James | Escalón «ver»: [mapa de la plata](conceptos/mapa-de-la-plata.md) | **Propuesta** |
| Compras recurrentes («el primer martes de cada mes») | Chiara | Solicitudes programadas | **Extra** |
| Varios agentes, cada uno con su cupo | James | El diseño lo soporta (cada agente = una alcancía); el MVP muestra uno | **Extra** |
| Agente por WhatsApp | James | Otro adaptador de entrada sobre los mismos casos de uso | **Extra** |

## Por qué esto puede ganar

| Criterio | Peso | Qué mostramos |
|---|---|---|
| Impacto en el reto | 30 % | Las tres exigencias (reglas, control humano, transparencia) son el producto, no un añadido. El agente paga **y** ahorra: cubre dos de los tres verbos del reto |
| Innovación | 20 % | El límite no es una instrucción al modelo: es un saldo separado que se agota. Y el reparto por prioridad responde a ingresos que cambian, no a un porcentaje fijo |
| Viabilidad técnica | 20 % | Una operación completa de cada tipo (reparto y compra) funcionando sin depender de claves ni de red |
| Viabilidad de implementación | 20 % | Usa productos que Belo ya tiene (alcancías, transferencias, conversión, aprobación con código). Cambiar el simulado por el MCP real es cambiar un adaptador |
| Presentación | 10 % | Una historia: «a Jose le pagan distinto cada mes; así su plata se ordena sola y su agente compra sin poder pasarse» |

## La demo en una historia

Jose tiene un taller de electrónica y vende a clientes de otros países.

1. Le entra un pago de US$600. El agente propone: US$250 a alquiler, US$90 a impuestos (15 %), US$60 a emergencia, US$100 al cupo del agente, US$100 libres. Explica por qué. Jose aprueba con su código.
2. Jose pide: «necesito un cargador de 65 W USB-C, máximo US$40». El agente trae tres opciones con su % de coincidencia; una es de una marca que Jose ya compró.
3. Jose aprueba. El cupo baja a US$60,95 y el movimiento queda explicado.
4. Un mes malo: entran US$200. El reparto cubre primero el alquiler y avisa que no alcanza para recargar el cupo. El agente no puede comprar más: el cupo manda.
