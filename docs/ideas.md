# De las ideas de la reunión al producto

En la reunión del 28-nov salieron varias ideas. No compiten: son etapas del mismo recorrido de la plata. Este documento dice dónde quedó cada una.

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
