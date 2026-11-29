---
tipo: referencia
estado: vigente
actualizado: 2026-11-28
tags: [entrega, belo, reglas]
---

# Lo que se dijo en las sesiones de la hackatón

Resumen del kickoff y de la sesión de Belo (28-nov) para quien no las vio. Las transcripciones no se suben porque tienen nombres y correos de participantes. Las frases entre comillas son textuales.

## Lo que hay que entregar

| Qué | Detalle |
|---|---|
| **Video pitch** | «máximo de 3 minutos contando el problema, su solución y cómo funciona». En español. Lo preparamos para 2 minutos ([pitch.md](pitch.md)) |
| **Demo desplegado** | «el link donde podamos probar su proyecto funcionando». Prefieren una app web: «mientras menos [pasos para el juez] mejor» |
| **Repositorio público** | Obligatorio en el reto de Belo: no basta con el demo. Debe seguir público domingo, lunes y martes |

- **Cierre:** **domingo 29-nov a las 5:00 p. m.** para el reto Banca Agéntica (extensión anunciada por la organización el sábado por el inconveniente con el MCP; los demás retos siguen a las 12:00 del mediodía). Finalistas: el lunes. En el kickoff era a las 12:00, «en punto», sin extensiones. Se sube en **HackRadar**.
- **Código nuevo:** todo el código se hace este fin de semana. Lo reutilizado se declara en el README (ya está declarado).
- **No pisar otro reto:** un proyecto de otro reto «no va a ser aceptable». Entregar una plantilla tampoco.

## Cómo se evalúa

Pesos oficiales (recordatorio de la organización, 28-nov por la noche):

| Peso | Criterio | Pregunta del jurado |
|---|---|---|
| 30 % | Impacto en el reto | ¿Qué tan bien resuelve el problema real que planteó la empresa? |
| 20 % | Innovación | ¿Va más allá de lo obvio y usa la IA con intención? |
| 20 % | Viabilidad técnica | ¿Funciona de verdad y el código lo respalda? |
| 20 % | Viabilidad de implementación | ¿La empresa podría adoptarlo con sus restricciones reales? |
| 10 % | Presentación | ¿Comunican bien el problema, la solución y el impacto? |

Calendario después de la entrega: un prejurado revisa repo, pitch y demo de unos 150 proyectos. Los finalistas de **Banca Agéntica se anuncian el lunes en la mañana** (los demás retos, el domingo) y presentan **en vivo ante el jurado final de Belo y Mycelium el lunes 30 o el martes 1-dic**. Los ganadores se anuncian el miércoles hacia las 17:00 hora Colombia. Premio del reto Belo: US$500 por equipo y cupos en programas de 30X.

Reto extra «Construye en público» (opcional): publicar el avance en redes con #hackaton30x, etiquetando a 30X y Makers, hasta el martes 1-dic.

## Lo que contó Belo

**Cifras:** 3,6 millones de usuarios registrados (unos 2,5 millones verificados), 110 millones de transacciones y 810.000 tarjetas. Fundada en 2021 en Argentina, con inversión de Tether. Presente en Colombia, Venezuela, Brasil, Perú, Argentina, Bolivia y México.

**Productos:** cuenta virtual en USD y EUR; cambio entre monedas latinoamericanas sin comisión; envíos a más de 50 países; tarjeta **Lux**, global y emitida en Puerto Rico; QR y Pix; USDT/USDC con rendimiento «hasta el 10 %»; transferencias por belotag; «compra automática», que es ahorro periódico; gift cards. El pago de servicios funciona solo en Argentina. Hay un **link de pago** para recibir dólares desde EE. UU. con Cash App, sin costo.

**El MCP:** es la primera versión, «un enchufe». Hace transferencias, consulta saldos y analiza movimientos. La documentación está en Notion, dentro de HackRadar, y pide belotag y KYC. **No mencionaron** webhooks, cobros a terceros, alcancías por API, aprobaciones ni comisiones para comercios. Por eso eso va simulado ([belo.md](belo.md)).

**Lo que Belo dijo querer de los equipos:**

- Un agente que paga compras o servicios «dentro de un presupuesto… y si necesita más me pregunte».
- Ayudar a freelancers a «cobrarle a clientes… guardar la plata de impuestos… gastos fijos», y que el agente «separa un porcentaje de cada ingreso».
- Un agente de suscripciones y tarjetas que detecte «un cobro raro» y congele la tarjeta.
- Buscan «personas y negocios» cuyo dinero «vive entre fronteras». «No buscamos ser un pasamanos».
- Copiar lo que Belo ya tiene «no es innovador».

## Qué significa para nosotros

1. **El reparto y la compra con presupuesto y aprobación son el centro.** Responden casi palabra por palabra a lo que Belo pidió. En el pitch y en la UI usamos sus palabras: presupuesto, «me pregunte», porcentaje de cada ingreso.
2. **La venta se presenta como cobrar ventas entre fronteras.** El comprador está en otro país; no es dropshipping en sí. Así queda dentro del foco de Belo y lejos del otro reto («Plata sin fronteras»).
3. **«Habilidad técnica» pide código que respalde la demo.** Motor con pruebas, API real y un Belo simulado con la forma de lo que Belo tiene. Siempre se dice «Belo simulado».
4. **Algo pequeño que funcione gana.** El flujo de la demo no puede romperse; antes de agregar algo, se asegura lo que ya está.
5. **La UI no puede verse «hecha por IA».** Hay que cambiar las fuentes y los estilos que vienen por defecto.
6. **El README es parte de la evaluación:** qué hace, el stack, cómo instalarlo y el roadmap. La mayoría de los jurados revisa el repo.
7. **Lo que proponemos y Belo no tiene se presenta como mejora encima de Belo**, no como producto nuevo: alcancías → reparto automático; saldo → cupo con reglas; movimientos → historial explicado y mapa de la plata; link de pago en USD → link para ventas en Latinoamérica.
