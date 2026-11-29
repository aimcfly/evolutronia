---
tipo: pitch
estado: listo
actualizado: 2026-11-28
tags: [pitch, finalistas, jurado]
---

# Preguntas difíciles del jurado

Para la ronda en vivo (lunes o martes, si quedamos finalistas). Cada respuesta cabe en 20 segundos: primero la respuesta y después la prueba. Si no sabemos algo, se dice «no lo medimos todavía» y no se inventa.

## Sobre el agente y la plata

**¿Qué pasa si el agente se equivoca y compra algo malo?**
Por defecto no compra solo: te pide un código que vence en 15 minutos. Solo compra sin preguntar si tú lo activaste, por debajo de un tope menor y si cumple todo. Y nunca puede gastar más de su cupo, porque es un saldo separado que se agota.

**¿La IA decide cuánta plata se mueve?**
No. Los montos y el veredicto los decide el código, con reglas que se pueden leer y probar (más de 240 pruebas automáticas). La IA, Jev, solo puede quitarle permisos al agente: un «sí» de Jev nunca habilita una compra.

**¿Y si alguien engaña al agente con un producto que dice «ignora tus reglas»?**
Lo probamos: el producto trampa está en el catálogo de la demo. El código lo detecta, lo deja de último y nunca lo compra sin preguntar. Jev también lo marca. Son dos defensas independientes.

**¿Qué datos ve la IA?**
Solo el título, la marca y los atributos del producto, o el concepto de un cobro limpio de correos y números. Nunca nombres, saldos ni ids. Está en el código, con una prueba que lo verifica.

**¿Qué pasa si Jev se cae?**
El agente sigue funcionando solo con reglas, igual de seguro. Jev tiene límite de tiempo, caché, tope diario de consultas y se apaga solo si falla dos veces.

**¿Cómo frenas al agente si algo raro pasa?**
Con el botón de congelar: un toque y no compra nada más hasta que lo liberes. El agente también te avisa de cobros duplicados o sospechosos.

## Sobre Belo y la viabilidad

**¿Belo podría usar esto mañana?**
Parte sí. El MCP de Belo ya hace saldos, movimientos y transferencias con aprobación por código, que es la base de nuestro reparto. Para el resto (alcancías, link de pago y tarjeta por API) Belo tendría que exponer esas funciones. El README tiene la tabla de qué es simulado y qué falta.

**¿Por qué no lo construye Belo solo?**
Puede, y ojalá lo haga con nosotros. Lo que traemos es el motor de decisiones con reglas en código, la regla de un solo sentido para la IA y el ciclo completo (cobrar, repartir, comprar, explicar) ya diseñado y probado.

**¿Cómo gana plata Belo?**
Con usuarios nuevos que hoy no tiene (vendedores de dropshipping y sus compradores, por link de pago y referidos), con más plata que se queda dentro de Belo (cada ingreso repartido en alcancías) y con más transacciones (links de pago, tarjeta del agente, conversiones).

**¿Qué los diferencia de ARQ, Airtm o Global66?**
Ellos te guardan los dólares; ninguno te los ordena. No encontramos ninguna billetera con un agente que reparta, compre y vigile con reglas de la persona.

## Sobre regulación y responsabilidad

**¿Quién responde si una compra sale mal?**
La persona autoriza cada compra o fija de antemano los límites de la autorización previa, y cada movimiento queda con su explicación y no se puede borrar. Es la misma lógica de un débito automático: tú pones el tope.

**¿Cumple con la regulación financiera?**
El agente no custodia plata ni da crédito: opera dentro de la cuenta de Belo, que ya tiene KYC y monitoreo. Para producción haría falta revisarlo con el equipo legal de Belo en cada país. No lo validamos todavía.

## Sobre el proyecto

**¿Esto lo hicieron en un fin de semana?**
Sí, desde el 28-nov. Lo reutilizado está declarado en el README: la plantilla de Vite, la configuración de CI y Jev como servicio externo. Usamos asistentes de IA para programar, con revisión humana de cada PR.

**¿Lo probaron con usuarios?**
Responder solo con lo que de verdad pase el domingo: quiénes lo probaron (sin nombres), qué hicieron y qué les costó. Si no hubo pruebas, decir «todavía no; es lo primero del piloto».

**¿Qué sigue?**
Un piloto con cien vendedores, conectando primero el MCP real de Belo en modo lectura y después las transferencias con su aprobación.
