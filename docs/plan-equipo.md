---
tipo: plan
estado: vigente
actualizado: 2026-11-28
tags: [equipo]
---

# Plan de trabajo

Todo lo que hay que hacer para llegar a un prototipo funcional y a los entregables del reto: qué frentes hay, quién lleva cada uno, en qué orden y cómo sabemos que terminó. Reglas de ramas y PR: [`../CONTRIBUTING.md`](../CONTRIBUTING.md).

## 1. Qué entregamos

El reto pide tres cosas; sumamos lo que conviene tener listo.

| Entregable | Qué es | Responsable |
|---|---|---|
| **Demo (URL)** | Enlace a la app funcionando en internet, en modo demostración: datos simulados, sin claves, con botón para reiniciar. Muestra un reparto y una compra de punta a punta | Jose (despliegue y seguridad) |
| **Video de la demo (URL)** | La demo grabada en 2–3 minutos, en un enlace no listado. Es el respaldo si la app en línea falla y lo que ve un jurado con poco tiempo | Chiara |
| **Pitch (URL)** | **Video de máximo 3 minutos, en español** (lo preparamos para 2): problema, solución y cómo funciona. Guion en [`pitch.md`](pitch.md) | James |
| **Repositorio público** | Este repo, con README que explique qué es y cómo correrlo | James |
| Belotag | Quien tenga cuenta en Belo registra su belotag en «Equipos» de HackRadar | Cada quien |
| Construye en Público (reto extra) | Contar en redes lo que vamos construyendo | Quien quiera; opcional |

## 2. Qué significa «prototipo funcional»

Está listo cuando una persona que no es del equipo puede, en el navegador y sin ayuda:

1. Ver su saldo y sus alcancías.
2. Crear el agente, darle cupo y ponerle reglas.
3. Registrar un ingreso, ver la propuesta de reparto con su explicación y aprobarla con el código.
4. Pedir una compra, ver los candidatos con su % y sus razones, y aprobarla.
5. Ver que el cupo bajó y que cada movimiento quedó explicado en el historial.
6. Intentar una compra que supera el cupo y ver que el agente la rechaza y explica por qué.

Y además: funciona **sin ninguna clave y sin internet**, los datos sobreviven a reiniciar el servidor, y las verificaciones automáticas están en verde.

## 3. Los frentes de trabajo

### 3.1 Motor de decisiones — James

El cerebro: código puro, sin base de datos ni red. Mapa completo en [`motor-decisiones.md`](motor-decisiones.md).

- Filtros duros (cupo, topes, categoría, marca, moneda), cada uno con su razón.
- Puntuador por reglas: requisitos, historial de compras, preferencias.
- Control financiero del mes y veredicto (`EJECUTAR`, `PEDIR_APROBACION`, `RECHAZAR`).
- Reparto de un ingreso por prioridad.
- Puntuador con modelo de decisión (Jev), según [`consultas-modelo-decision.md`](consultas-modelo-decision.md).

### 3.2 Backend — Jose

FastAPI. Traduce el contrato ([`contrato-api.yaml`](contrato-api.yaml)) a casos de uso.

- Casos de uso: crear agente, asignar cupo, cambiar reglas, solicitar compra, aprobar, rechazar, registrar ingreso, guardar plan de reparto, listar operaciones y movimientos.
- Flujo de aprobación: código de un solo uso, vencimiento a los 15 minutos, intentos limitados, revalidación antes de pagar, idempotencia.
- Errores con el formato del contrato y validación de toda entrada.

### 3.3 Base de datos — Jose

SQLite con SQLAlchemy (cero instalación; pasa a Postgres cambiando una URL). Tablas:

| Tabla | Guarda | Notas |
|---|---|---|
| `agentes` | nombre, alcancía asociada, reglas | Las reglas como columnas, no como texto libre |
| `alcancias` | nombre, saldo en centavos, moneda | Incluye la del agente (`agente:<id>`) y el saldo principal |
| `planes_reparto` | renglones ordenados: alcancía, tipo (fijo o porcentaje), valor | El orden es la prioridad |
| `ingresos` | monto, concepto, fecha | Para la situación del mes |
| `solicitudes` | qué se pidió, requisitos, decisión y razones | La decisión se guarda tal como salió del motor |
| `operaciones` | tipo (compra o reparto), monto, estado, código (guardado como hash), vencimiento, clave de idempotencia | Clave de idempotencia única |
| `movimientos` | operación, monto, fecha, explicación | Solo se insertan; nunca se editan ni se borran |

Toda la plata en centavos enteros. Un comando crea las tablas y otro carga los datos de demostración.

### 3.4 Integración con Belo y Dropi — Jose (los dos simulados)

- **Belo simulado**: saldo principal, alcancías, mover plata, pagar. Se comporta como el MCP real descrito en [`belo.md`](belo.md), incluida la aprobación con código.
- **Extra**: adaptador al MCP real, solo consultas (saldos, movimientos, alcancías). Nunca operaciones: las cuentas tienen plata real.

### 3.5 Frontend — Chiara

React + Vite + TypeScript. Empieza contra respuestas de ejemplo del contrato, sin esperar al backend.

| Pantalla | Qué muestra |
|---|---|
| Inicio | Saldo principal, alcancías, cupo del agente, lo último que pasó |
| Agente | Crear agente, darle cupo, editar reglas |
| Pedir compra | Formulario (y chat, si llega); candidatos con % y razones; veredicto y explicación |
| Bandeja de aprobación | Operaciones pendientes, «correo simulado» con el código, cuenta regresiva, aprobar o rechazar |
| Finanzas | Plan de reparto, registrar ingreso, propuesta de reparto |
| Historial | Movimientos con su explicación |

Además: estados de carga, de error y vacíos; que se vea bien en el proyector y en un celular.

### 3.6 Capa de agente (IA) — James (explicador); chat como extra

Es la parte que conversa: traduce lo que la persona escribe a una solicitud para el motor y explica en lenguaje simple lo que el motor decidió. No decide montos ni aprueba nada. El explicador por plantilla es obligatorio; el chat con IA (`/chat`) pasa a extra y lo toma quien termine primero.

- **Explicador**: convierte las razones del motor en un texto simple. Primero por plantilla (siempre funciona); después con modelo, que solo mejora la redacción y no toca cifras.
- **Orquestador**: `/chat` que convierte «necesito un cargador…» en una solicitud. Usa los mismos casos de uso que el formulario; no tiene permisos extra.

### 3.7 Catálogo y datos de demostración — James

- Catálogo simulado de ~40 productos (electrónica y componentes), con casos trampa: uno casi igual pero incompatible, uno con instrucciones al agente en el título, uno de marca vetada, uno con título que contradice su ficha.
- Datos sembrados para la historia de [`ideas.md`](ideas.md) y un comando para dejar la demo como nueva.

### 3.8 Pruebas y calidad — cada quien en lo suyo

- Motor: pruebas primero. Casos obligatorios en `motor-decisiones.md`.
- Backend: una prueba por endpoint del camino feliz, más los casos de plata: código vencido, doble aprobación, cupo insuficiente.
- Frontend: pruebas de utilidades y del cliente de la API.
- De punta a punta: el guion de la sección 2, hecho a mano antes de cada integración a `main` importante.

### 3.9 Seguridad — Jose, con todos

Jose revisa la versión pública antes de publicar el enlace. James apoya con un ataque simulado como segunda mirada.

Reglas y amenazas en [`seguridad.md`](seguridad.md). Tareas concretas:

- Prueba de que un título con instrucciones no cambia el veredicto.
- Prueba de que ningún dato de la persona viaja al modelo de decisión.
- Revisión de seguridad antes de la entrega.
- Ninguna clave en el repo: gitleaks en cada commit y en CI.

### 3.10 Repo, CI y documentación — James

- Protección de `main`, CI en verde, README final con capturas.
- Mantener el contrato y los documentos al día con lo que realmente se construyó.

### 3.11 Versión pública (Demo URL) — Jose

- Un solo enlace: el backend sirve también el frontend ya compilado, así no hay dos servicios ni problemas de CORS.
- Modo demostración obligatorio: Belo simulado, sin claves de modelos (nadie puede gastar nuestros créditos), datos sembrados y botón «reiniciar demo».
- Sin modo de depuración y sin mostrar errores internos. Límite de peticiones.
- El proveedor se elige en la fase 3, priorizando uno gratis que no tarde en despertar cuando el jurado abra el enlace. Se verifica antes en su documentación vigente.
- Prueba final: abrir el enlace desde un celular, sin sesión iniciada, y hacer la demo completa.

### 3.12 Pitch — James · Video de respaldo — Chiara

- Guion de 3 a 5 minutos: problema → historia de Jose → demo → por qué Belo lo puede usar mañana → qué sigue.
- Ensayo con cronómetro. Video de respaldo grabado.
- Diapositivas mínimas: el ciclo de la plata, las tres exigencias del reto y cómo las cumplimos, el mapa a los productos de Belo.

### 3.13 Skill de ventas (propuesta, pendiente de aprobar) — repartida por capas

Detalle en [`conceptos/skill-ventas.md`](conceptos/skill-ventas.md). Una sola venta de punta a punta, todo simulado.

| Quién | Tarea |
|---|---|
| James | En `domain/`, con la prueba primero: validar el pago (firma, monto, pedido, una sola vez), decidir el despacho, calcular la ganancia y mandarla al reparto |
| Jose | Belo simulado: crear link de pago, pagar link, webhook firmado; Dropi simulado (catálogo pequeño, pagar costo, orden de despacho); endpoints en el contrato |
| Chiara | Estilo visual común (app y pitch) desde la primera hora. Página de venta (dos precios, invitación a Belo, rótulo «Belo simulado») y aviso de venta al vendedor |
| James | Productos de ejemplo de la tienda y la venta dentro de los datos de la demo |

Se recorta antes que la compra: si falta tiempo, la venta queda solo en el pitch.

## 4. Quién lleva qué

| Quién | Frentes | Carpetas propias |
|---|---|---|
| **James** | Motor (3.1), explicador (3.6), catálogo y datos (3.7), repo y documentación (3.10), pitch (3.12) | `backend/src/evolutronia/domain/`, `adapters/outbound/puntuador/`, `adapters/outbound/llm/`, `adapters/outbound/catalogo/`, datos sembrados, `docs/` |
| **Jose** | Backend (3.2), base de datos (3.3), Belo y Dropi simulados (3.4), seguridad (3.9), Demo URL (3.11) | `adapters/inbound/http/`, `adapters/outbound/persistence/`, `adapters/outbound/belo/`, `adapters/outbound/dropi/`, `application/use_cases/` |
| **Chiara** | Frontend (3.5), estilo visual, video (3.12) y aprobación de PR | `frontend/` |

Compartido (se cambia por PR corto y avisando): `docs/contrato-api.yaml`, `domain/models.py`, `application/ports.py`.

Fernanda no respondió (28-nov): el equipo asumió sus tareas. Si se suma, se le devuelven el chat (`/chat`), el catálogo y los datos de la demo. Extras descartados: conexión real con Belo.

## 5. Tareas en orden

Cada tarea es una rama y un PR.

### James

1. `feat/motor-filtros`: filtros duros con sus razones. Pruebas primero.
2. `feat/motor-coincidencia`: puntuador por reglas.
3. `feat/motor-veredicto`: control financiero y veredicto. Con esto `decidir()` está completo.
4. `feat/motor-reparto`: `repartir(ingreso, plan)`, con la prueba de que la suma cuadra al centavo.
5. `feat/motor-jev`: puntuador con modelo de decisión, con lista blanca de datos, caché, tope de consultas y caída a reglas.
6. `feat/motor-ventas`: validar el pago (firma, monto, una sola vez) y decidir el despacho.
7. `feat/catalogo-simulado` y `feat/demo-datos`: productos con casos trampa, datos sembrados y comando para reiniciar la demo.
8. `feat/agente-explicador`: explicaciones por plantilla.
9. `docs/pitch`: diapositivas, guion y presentación (Pitch URL).
10. `docs/readme-final`: README con capturas, cómo correr la demo y los tres enlaces.

### Jose

1. `feat/belo-simulado`: saldo, alcancías, mover, pagar idempotente.
2. `feat/api-persistencia`: tablas y repositorios.
3. `feat/api-agentes`: crear agente, ver, cambiar reglas, asignar cupo.
4. `feat/api-solicitudes`: `solicitar_compra` (al inicio con un motor de mentira que siempre pide aprobación; luego se enchufa el real).
5. `feat/api-aprobaciones`: aprobar y rechazar, con código, vencimiento, revalidación e idempotencia.
6. `feat/api-finanzas`: plan de reparto, registrar ingreso, propuesta y su aprobación.
7. `feat/dropi-simulado`: catálogo de la tienda, pago del costo y orden de despacho.
8. `chore/deploy-demo`: la versión pública en modo demostración (sección 3.11).
9. Revisión de seguridad de la versión pública antes de compartir el enlace.

### Chiara

1. `feat/ui-base`: estructura, navegación, cliente de la API con los tipos del contrato, respuestas de ejemplo.
2. `feat/ui-agente`: crear agente, cupo y reglas.
3. `feat/ui-compra`: pedir compra, candidatos, veredicto y explicación.
4. `feat/ui-bandeja`: pendientes, correo simulado, aprobar y rechazar.
5. `feat/ui-finanzas`: plan de reparto, ingreso, propuesta, alcancías.
6. `feat/ui-historial`: movimientos explicados. Y la pantalla de inicio.
7. `feat/ui-venta`: página de venta y aviso de venta (skill de ventas).
8. `docs/video-demo`: video de la demo subido como enlace no listado (fase 3).

### Extra (quien termine primero)

1. `feat/agente-orquestador`: `/chat` con IA, usando los mismos casos de uso que el formulario.

## 6. Fases

| Fase | Duración | Qué debe quedar | Señal de que terminó |
|---|---|---|---|
| 0 · Base | hecha | Repo, estructura, contrato, CI, documentación | Todos clonan y corren las verificaciones en verde |
| 1 · En paralelo | 8–10 h | Cada quien avanza sus tareas 1 a 3 | Motor completo con pruebas; API responde con datos guardados; UI navegable con ejemplos |
| 2 · Integración | 3–4 h | UI ↔ API ↔ motor ↔ Belo simulado | Los puntos 3, 4 y 5 de la sección 2, en el navegador |
| 3 · Demo y pitch | 3–4 h | Datos sembrados, guion, video de respaldo, README final | Tres personas distintas hacen la demo sin ayuda |
| Extras | si sobra | Jev en vivo, chat, MCP real de consulta, conversión de monedas, compras recurrentes | — |

### Calendario

**Cierre oficial:** **domingo 29-nov a las 5:00 p. m.** para el reto Banca Agéntica (extensión anunciada por la organización el sábado por el inconveniente con el MCP; los demás retos siguen a las 12:00 del mediodía). Finalistas: el lunes. Nuestra meta: todo listo a las 2:00 p. m. y cargado en HackRadar a las 3:00 p. m. (2 h de margen). El calendario de abajo se corre en consecuencia; el estado al día está en el issue #10.

Después: el prejurado revisa repo, pitch y demo; los finalistas se anuncian el domingo desde las 18:00 y presentan en vivo ante Belo el lunes 30 o el martes 1-dic.

| Cuándo (Colombia / Argentina) | Qué |
|---|---|
| Sábado, hasta 9:00 p. m. / 11:00 p. m. | Fase 1: cada quien sus tareas 1 a 3 |
| Sábado 9:00 p. m. / 11:00 p. m. | Punto de control en Discord (15 min) |
| Sábado noche a domingo 6:00 a. m. / 8:00 a. m. | Fase 2: integración, y tareas 4 a 6 de quien pueda |
| Domingo 6:00 a 8:30 a. m. / 8:00 a 10:30 a. m. | Fase 3: datos sembrados, ensayo, video de respaldo, README |
| Domingo 8:00 a. m. / 10:00 a. m. | Demo (URL), video y Pitch (URL) listos y probados desde otro equipo |
| Domingo 8:30 a. m. / 10:30 a. m. | **Congelamos**: solo arreglos de la demo. Nada nuevo entra a `main` |
| Domingo 9:30 a. m. / 11:30 a. m. | Proyecto cargado en HackRadar, con media hora de margen |

Con este plazo, los extras de la tabla anterior quedan fuera salvo que la fase 2 termine antes del amanecer.

**Punto de control al final de la fase 1:** 15 minutos en Discord. Cada quien muestra lo suyo funcionando. Si algo va atrasado, se recorta alcance ahí, no al final.

## 7. Qué se recorta primero si falta tiempo

1. `/chat` (queda el formulario).
2. Modelo de decisión en vivo (queda el puntuador por reglas).
3. Plan de reparto editable (queda un plan sembrado).
4. Modo automático en la UI (queda la aprobación).

Lo que **no** se recorta: un reparto y una compra completos, con reglas, aprobación y explicación. Eso es el reto.

## 8. Lista de entrega

- [ ] Los seis puntos de la sección 2 funcionan en una máquina recién clonada.
- [ ] CI en verde en `main`.
- [ ] README: qué es, cómo se corre, cómo cumple el reto, capturas.
- [ ] Ninguna clave ni dato personal en el repo ni en su historial.
- [ ] Revisión de seguridad hecha.
- [ ] Guion ensayado con cronómetro y video de respaldo grabado.
- [ ] Demo (URL) abre desde un celular sin sesión iniciada y la demo completa funciona ahí.
- [ ] Video de la demo y Pitch (URL) se abren para cualquiera que tenga el enlace.
- [ ] Proyecto cargado en HackRadar con los enlaces de repo, demo y pitch; belotags registrados.

## 9. Cómo usar los agentes de IA

- Antes de pedirle código a tu agente, dale `AGENTS.md`: ahí está el contexto del reto, la arquitectura y las reglas.
- Pídele una tarea de la lista, no «haz el backend». Una tarea, una rama, un PR.
- En `domain/`, pídele primero la prueba y luego el código.
- Revisa lo que genera antes de abrir el PR. Quien abre el PR responde por ese código.
- Si tu agente quiere tocar una carpeta de otra persona, o instalar una dependencia nueva, detente y avisa.
