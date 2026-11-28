---
tipo: referencia
estado: vigente
actualizado: 2026-11-28
tags: [belo]
---

# Belo: lo que sabemos de la plataforma

Conocimiento para el equipo y sus agentes. Cada dato dice de dónde salió; lo no confirmado está marcado.

## Qué es

Fuente: centro de ayuda oficial ([¿Qué es belo?](https://help.belo.app/es/articles/4868219-que-es-belo), [¿Dónde se puede usar belo?](https://help.belo.app/es/articles/5705628-donde-se-puede-usar-belo), [Compra automática](https://help.belo.app/es/articles/5926064-que-es-una-compra-automatica)), leído el 28-nov-2026.

Belo se define como «la billetera virtual pensada para **freelancers, trabajadores remotos y emprendedores que necesitan cobrar del exterior** y gestionar su dinero sin complicaciones». Es exactamente la persona de nuestro producto.

Qué permite hacer:

- Recibir transferencias locales e internacionales en pesos, dólares, euros, libras, reales y criptomonedas.
- Retirar fondos de PayPal, Payoneer, Wise, Deel, Binance y otras plataformas.
- Enviar dinero a más de 50 países; quien recibe obtiene su moneda local.
- Comprar, vender e intercambiar criptomonedas; depositarlas y retirarlas.
- Tarjeta prepaga Mastercard para pagar en cualquier comercio, eligiendo la moneda.
- Pagar con Pix en Brasil y con QR en Argentina, Bolivia, Brasil y Perú.
- **Compra automática**: la persona elige un monto y una frecuencia, y la app compra sola la moneda elegida (dólares digitales, Bitcoin, Ethereum) para ahorrar. Si no hay saldo, se pausa.

Datos que nos sirven:

- **Lo que entra del exterior llega como dólares digitales** (USD₮, USDC), atados al dólar. La persona decide si lo convierte a moneda local o lo deja así. Por eso nuestra demo trabaja en USD.
- Lema del producto: hacer todo desde una sola app, «cobrar, ahorrar, pagar, transferir».
- Aclaran que no dan recomendación financiera. Nuestro agente tampoco: ejecuta reglas de la persona, no aconseja inversiones.

Dónde opera: cuentas personales con documento de Argentina, Bolivia, Brasil, Chile, Colombia, Ecuador, México, Panamá, Paraguay, Perú, República Dominicana, Uruguay y Venezuela. Casi todas las funciones están en todos; la tarjeta, el pago de servicios y el retiro en efectivo solo en Argentina. La compra automática y las compras en tiendas virtuales están en los trece.

Ojo: **Belo no es Belvo.** Belvo es otra empresa (open finance, México). Al buscar documentación se mezclan.

## Qué implica para nosotros

| Hallazgo | Consecuencia |
|---|---|
| Belo ya le habla a freelancers y a quien cobra del exterior | No inventamos un cliente nuevo: resolvemos un dolor del cliente que Belo ya tiene. Suma en «impacto» y en «viabilidad de implementación» |
| Belo ya tiene «Compra automática» (ahorro programado) | **Choque de nombres.** En nuestra UI y en el pitch, la compra sin pedir permiso se llama «autorización previa», no «compra automática» |
| La Compra automática se pausa si no hay saldo | Es el mismo principio de nuestro cupo: el saldo manda. Buen puente para el pitch: «lo que Belo ya hace para ahorrar, llevado a un agente que también paga» |
| Los ingresos del exterior llegan desde PayPal, Payoneer, Wise, Deel | Los ingresos de la demo llevan esos orígenes: se siente real |
| La tarjeta solo existe en Argentina | No apoyamos la demo en la tarjeta; el pago sale del saldo de la alcancía |
| Compra automática de dólares digitales como ahorro | Extra natural: que una alcancía del reparto («ahorro») se convierta a dólares digitales |

## Problemas que resuelve (el ángulo del pitch)

- Fricción y costo al recibir pagos del exterior.
- Dificultad para mover saldos desde otras plataformas.
- Pérdida de valor por devaluación de la moneda local.
- Transferencias internacionales lentas y complejas.
- Herramientas financieras dispersas.

## El MCP de Belo

Fuente: guía oficial de la hackatón «belo para agentes · cómo conectar el MCP».

| Dato | Valor |
|---|---|
| URL | `https://b2b.belo.app/mcp` |
| Autenticación | OAuth. El agente se registra solo: no hace falta client ID ni secreto |
| Consultar | saldos, movimientos y **alcancías** |
| Operar | transferir, convertir monedas, retirar por pix |
| Aprobación | **cada operación que mueve plata la aprueba la persona en Belo, con un código que le llega por correo** |

Requisitos: cuenta de Belo con identidad verificada y estar inscrito en la hackatón (Belo da de alta el correo). Se entra con el correo de la cuenta de Belo.

Conectar en Claude Code:

```bash
claude mcp add --transport http belo https://b2b.belo.app/mcp
# luego, dentro de Claude Code: /mcp → belo → autenticar
```

En claude.ai / Claude Desktop: Configuración → Conectores → Agregar conector personalizado → nombre `belo`, URL la del MCP.

**Sin confirmar** (prensa y repos de otros equipos, no documentación oficial): que la primera versión ofrece ocho servicios, incluidos rendimientos, compra de cripto y manejo de tarjetas; y que la aprobación vence a los 15 minutos. Nosotros usamos 15 minutos en el simulado; si el dato real es otro, es una constante.

## Cómo se mapea nuestro producto a Belo

| Nuestro concepto | En Belo |
|---|---|
| Saldo principal | saldo de la cuenta |
| Alcancías del reparto (alquiler, impuestos, emergencia) | alcancías |
| Cupo del agente | una alcancía dedicada al agente |
| Reparto de un ingreso | transferencias del saldo a las alcancías |
| Detectar que entró un ingreso | consulta de movimientos |
| Aprobación con código | el flujo de aprobación propio de Belo |
| Ingreso en otra moneda (extra) | convertir monedas |

Por eso el adaptador `BeloGateway` tiene exactamente esas operaciones. En el MVP las cumple un simulado; el adaptador MCP real es un extra y no cambia el núcleo.

## Reglas para trabajar con el MCP real

- La cuenta de Belo de cada quien tiene **plata real**. Para desarrollar y para la demo se usa el simulado.
- Si alguien prueba el MCP real, solo consultas (saldos, movimientos, alcancías). Ninguna operación.
- Nunca se suben al repo tokens, respuestas reales del MCP ni datos de una cuenta.
