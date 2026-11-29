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

Dónde opera: cuentas personales con documento de Argentina, Bolivia, Brasil, Chile, Colombia, Ecuador, México, Panamá, Paraguay, Perú, República Dominicana, Uruguay y Venezuela. Casi todas las funciones están en todos; el pago de servicios y el retiro en efectivo solo en Argentina. Tarjetas: la Mastercard local es de Argentina; la tarjeta **Lux** es global (emitida en Puerto Rico, según la sesión del sponsor). La compra automática y las compras en tiendas virtuales están en los trece.

Ojo: **Belo no es Belvo.** Belvo es otra empresa (open finance, México). Al buscar documentación se mezclan.

## Qué implica para nosotros

| Hallazgo | Consecuencia |
|---|---|
| Belo ya le habla a freelancers y a quien cobra del exterior | No inventamos un cliente nuevo: resolvemos un dolor del cliente que Belo ya tiene. Suma en «impacto» y en «viabilidad de implementación» |
| Belo ya tiene «Compra automática» (ahorro programado) | **Choque de nombres.** En nuestra UI y en el pitch, la compra sin pedir permiso se llama «autorización previa», no «compra automática» |
| La Compra automática se pausa si no hay saldo | Es el mismo principio de nuestro cupo: el saldo manda. Buen puente para el pitch: «lo que Belo ya hace para ahorrar, llevado a un agente que también paga» |
| Los ingresos del exterior llegan desde PayPal, Payoneer, Wise, Deel | Los ingresos de la demo llevan esos orígenes: se siente real |
| La tarjeta local es de Argentina; la Lux es global | La demo paga desde el saldo de la alcancía; la tarjeta del agente (con controles) queda como visión sobre la Lux y la API de tarjetas |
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

## Cobros, comisiones y APIs (investigación del 28-nov)

Para la [skill de ventas](conceptos/skill-ventas.md). Las cifras de terceros se confirman antes del pitch.

### APIs para empresas («belo as a Service»)

Fuente: belo.app/en-us/apis. Para empresas, con acceso por contacto comercial; sin documentación pública de endpoints, sin sandbox y sin tarifas publicadas.

| Producto | Lo que dice la página | Lo usamos para |
|---|---|---|
| Accounts and balances | cuentas multimoneda por usuario (pesos, dólares, stablecoins) | saldo y alcancías |
| Local collections | CVU y alias en Argentina, Pix en Brasil, transferencias locales en Perú, Colombia y Bolivia | cobrar ventas |
| Conversion and FX | moneda local ↔ USDT/USDC, con tasa que se puede fijar antes de ejecutar | ingresos en otra moneda |
| Cross-border payments | pagos a cuentas bancarias, Pix o billeteras | pagarle a la plataforma de dropshipping |
| Cards | tarjetas Mastercard prepagas ligadas al saldo, «with real-time spending controls and authorization» | la tarjeta del agente con su cupo |
| Webhooks and reconciliation | eventos firmados en cada cambio de estado y reportes diarios | validar un pago |

La demo de la página muestra un link de cobro reutilizable (`belo.app/pay/...`) que vence en 24 h y se paga con «BeloPay». Nombres de las APIs en esa demo: Payments, Deposits, Balances, Swaps, Withdrawals. El `BeloGateway` simulado usa esa forma.

### Comisiones comparadas

| | Mercado Pago, link de pago (dinero al instante) | Belo |
|---|---|---|
| Colombia | 3,29 % + IVA | — |
| México | 3,49 % + MXN 4 + IVA | — |
| Entre usuarios | — | gratis por $belotag (guía de terceros) |
| Recibir de EE. UU. por ACH | — | 2 %, mínimo 5 USDC (guías de terceros) |

Fuentes: páginas de link de pago de Mercado Pago Colombia y México; guías de terceros sobre Belo. La comisión de Belo para un comercio no está publicada.

### Referidos y beneficios

- **Referidos:** quien invita puede ganar hasta 10.000 USDT al mes si sus invitados usan la app (centro de ayuda, «How does the referral program work»). Hubo una promoción con premio para quien invita y para el invitado; las condiciones vigentes no están confirmadas.
- **Para quien abre cuenta:** cuenta en dólares en EE. UU., Pix y QR, rendimientos de 3–4 % anual sobre stablecoins (prensa, 2025–2026).
- **Cashback:** en 2026 Belo lo recortó en la tarjeta y lo dejó solo para compras con cripto (entrevista al CEO, El Cronista). No se promete.

### Dropi

Países según el selector de dropi.co/registrate: 11 en Latinoamérica (Colombia, México, Panamá, Ecuador, Perú, Chile, Paraguay, Venezuela, Argentina, Guatemala, Costa Rica) y 11 en Europa. **Comparte 9 con Belo:** todos los de Latinoamérica menos Guatemala y Costa Rica.

## Lo que dijo Belo en la sesión del sponsor (28-nov)

Resumen de la transcripción (no se sube: tiene nombres de participantes).

- **Cifras:** 3,6 millones de usuarios registrados, unos 2,5 millones verificados, 110 millones de transacciones, 810.000 tarjetas. Fundada en 2021 en Argentina; inversión de Tether.
- **Productos:** cuenta virtual en USD y EUR; cambio entre monedas latinoamericanas sin comisión; envíos a más de 50 países; tarjeta Lux; QR y Pix; USDT/USDC con rendimiento «hasta el 10 %»; transferencias internas por belotag; «compra automática» (ahorro periódico); gift cards. Existe un **link de pago** para recibir dólares desde EE. UU. con Cash App, sin costo.
- **MCP:** primera versión, «un enchufe»: transferencias, saldos y análisis de movimientos. No se mencionaron webhooks, cobros a terceros, alcancías, aprobaciones ni comisiones de comercio. Documentación en Notion dentro de HackRadar (pide belotag y KYC).
- **Ideas que Belo dijo querer:** un agente de suscripciones y tarjetas que detecte «un cobro raro» y la congele; ayudar a freelancers a cobrar, guardar lo de impuestos y gastos fijos; «separa un porcentaje de cada ingreso»; un agente que paga compras o servicios «dentro de un presupuesto… y si necesita más me pregunte». Buscan «personas y negocios» cuyo «dinero vive entre fronteras»; «no buscamos ser un pasamanos». Copiar lo que Belo ya tiene «no es innovador».

**Qué cambia para nosotros:**
- El reparto y la compra con presupuesto y aprobación responden casi literalmente a lo que Belo pidió. Son el centro del pitch.
- La skill de ventas se presenta como **cobrar ventas entre fronteras** (compradores en otros países), no como dropshipping en sí, para quedar en el foco de Belo y lejos del otro reto («Plata sin fronteras»).
- El link de pago real existe para dólares desde EE. UU. y también para cobros en pesos (pruebas del 28 y 29-nov). Lo simulado es crearlo por API y el aviso firmado al pagarse.

## Competencia directa (investigación del 28-nov)

| Competidor | Qué tiene | Qué le falta frente a Belo + nuestro agente |
|---|---|---|
| ARQ (antes DolarApp; nuevo nombre desde marzo de 2026, levantó US$70 millones, más de 2 millones de usuarios según la empresa) | Dólares y euros digitales (USDC), pagos internacionales con tarifa fija de US$3, tarjeta, pago de facturas | Opera en 4 países (MX, AR, CO, BR); sin agente |
| Airtm | Saldo en USDC, cuentas personales y de negocio, recarga P2P | Sin agente ni reparto |
| Global66 | Dólares fiat, envíos | Sin agente |
| Lemon | Billetera cripto con tarjeta | Sin agente |
| Nequi (Colombia) | Asistente que sugiere ahorrar | Solo sugiere; no actúa con reglas ni entre fronteras |
| Prometeo, Belvo (MCP) | Infraestructura de «banca agéntica» para empresas | No es un producto para personas |

**El hueco:** no encontramos ninguna billetera que ofrezca hoy un agente para personas que actúe con reglas entre fronteras. En el pitch se dice «ninguno lo ofrece hoy», sin afirmar más. Lo que la competencia no copia rápido: el reparto en varias monedas (el colchón en dólares que rinden) y el cobro de ventas en los 13 países de Belo.

Fuentes: Infobae y El Cronista (ARQ), arqfinance.com, Global66, La República, Latam Fintech, Finextra (Prometeo), Open Banking Expo (Belvo), Latin Times (Nequi).

## La app por dentro (capturas del 28-nov, versión 7.26.0)

Capturas de una cuenta del equipo; no se suben porque muestran datos personales.

- **Menú «Usar mi plata»:** compra automática, monedas de pago, **belopay**, cambiar monedas, comprar BTC, **tarjeta global**, **Saving pots** (las alcancías), pagar con Pix, **belo benefits**, estadías con descuento y belo air.
- **Traer plata:** retirar de Payoneer, depositar USDT, depositar pesos colombianos.
- **Entre fronteras:** transferencia mundial, enviar USDT, bolívares, cripto y euros. **Pagar en Latinoamérica con QR** desde el saldo: Argentina, Perú, Bolivia, Colombia y Brasil.
- **Mi plata:** saldo total en la moneda que elija la persona. Lo disponible puede rendir: **COLt (pesos colombianos digitales) con 14,24 %**, y «hasta +14,24 %» al sumar monedas. Lo reservado va en las Saving pots.
- **Tarjeta global:** Visa Platinum **virtual**, emitida en el exterior (compras internacionales sin impuestos), gratis, en Google Pay, hasta 3 tarjetas virtuales por año, y pide un saldo mayor a 25 USDT.

**Qué usamos de esto:**
- El colchón del reparto puede guardarse en una moneda que rinde: COLt o USDT. Es el ejemplo del pitch: «tu emergencia en COLt rinde 14 %».
- El botón «Pagar con Belo» de la página de venta es **belopay**.
- La tarjeta del agente es **una de las 3 tarjetas virtuales** que la persona puede pedir: una tarjeta solo para el agente, con su cupo.
- Los beneficios para el comprador: ver [belopay y beneficios para el comprador](#belopay-y-beneficios-para-el-comprador-29-nov).
- La UI de la demo debería sentirse como Belo: fondo oscuro, acento verde menta y violeta.

## Prueba real del link de pago (28-nov)

James creó en la app un link de pago por COP 100.000, lo abrió y lo pagó desde su banco. Flujo observado:

1. El link llega por WhatsApp y abre una **página web** de Belo, no la app.
2. Pide nombre, cédula, correo y banco del que paga.
3. Abre la app del banco (Bancolombia), que pide su propia validación de seguridad.
4. Se confirma la transacción y la plata entra a Belo.

**Qué significa:** en Colombia, quien paga **no necesita tener Belo**: paga desde su banco por una página web (el flujo parece PSE).

**Segunda prueba (29-nov):** James creó otro link con un monto, se lo mandó por WhatsApp a una segunda persona y esa persona lo pagó. El link se comparte por cualquier canal y lo paga alguien distinto de quien lo creó.

**Para la skill de ventas:** la gran fricción («el comprador tiene que descargar Belo») desaparece. El comprador paga desde su banco sin instalar nada, y descargar Belo pasa a ser una opción con beneficios, no un requisito. El link de pago que antes dábamos por simulado **existe de verdad para cobros en pesos**; lo que seguimos simulando es crearlo por API y recibir el aviso automático (webhook) cuando se paga.

## belopay y beneficios para el comprador (29-nov)

**Nuestra diferencia:** hoy el link de Belo se crea a mano y se manda por WhatsApp, uno por uno. Nosotros lo llevamos al checkout de la tienda del vendedor (su página hecha con IA, Tiendanube o Shopify): cada pedido genera su link, el pago confirmado habilita el despacho y la ganancia se reparte sola en las alcancías. **No creamos tiendas ni se vende dentro de Belo:** Belo cobra y el vendedor lo administra en su app. Para Belo es un canal nuevo de adquisición.

| Dato | Detalle | Fuente | Confianza |
|---|---|---|---|
| Qué es belopay | Cobrar a clientes en pesos o cripto desde el saldo de Belo, reales por Pix o BTC por Lightning; se acredita al instante | [Ayuda de Belo](https://intercom.help/belo/en/articles/8441336-belopay-how-to-charge-your-customers-in-pesos-reais-or-cryptocurrencies) (oct-2026) | Alta |
| Comisión del vendedor | Saldo de Belo: sin comisión indicada · Pix 2,5 % · Lightning 1,5 % | Misma | Alta |
| Pagar sin cuenta | El comprador no necesita cuenta; recibe el comprobante por correo; el link vence a las 24 h | [Ayuda de Belo](https://intercom.help/belo/en/articles/9981450-how-to-pay-a-belopay-link) (ago-2026) | Alta |
| Rendimiento en USDT/USDC | Cerca de 3 % anual, variable | [iProfesional](https://www.iprofesional.com/finanzas/455851-hace-trabajar-tus-criptomonedas-plataformas-que-mas-pagan-por-bitcoin-ethereum-y-usdt) (jul-2026) | Media |
| Belo Travel | Hasta 65 % de descuento en más de 100.000 alojamientos | [belo.app/travel](https://www.belo.app/en-us/br/travel) | Alta |
| Referidos | Hasta 10.000 USDT/USDC al mes según el volumen de los invitados en sus 3 primeros meses; las compras con belopay no cuentan | [Ayuda de Belo](https://intercom.help/belo/en/articles/8178516-how-does-the-referral-program-work) | Alta |

**Al comprador se le ofrece:** pagar menos con Belo (el vendedor le pasa parte de la comisión que se ahorra), pagar sin crear cuenta, confirmación al instante y, si abre cuenta, dólares digitales con rendimiento y descuentos en viajes.

**No se promete:** protección al comprador ni reembolsos (Belo no publica una política), bono fijo de bienvenida, cashback fijo ni descuentos en comercios con vigencia sin confirmar.
