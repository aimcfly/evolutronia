# Plan del equipo

Quién hace qué, en qué orden y contra qué se integra. Reglas de ramas y PR: [`../CONTRIBUTING.md`](../CONTRIBUTING.md).

## Reparto

Cada persona es dueña de sus carpetas. Así cuatro personas con sus agentes no se pisan.

| Quién | Paquete | Carpetas propias |
|---|---|---|
| **James** | Motor de decisiones y reparto de ingresos | `backend/src/evolutronia/domain/`, `adapters/outbound/puntuador/`, `docs/` |
| **Jose** | Backend: API, base de datos, Belo simulado | `adapters/inbound/http/`, `adapters/outbound/persistence/`, `adapters/outbound/belo/`, `application/use_cases/` |
| **Chiara** | Frontend + líder de PR | `frontend/` |
| **Dev 4** | Capa de agente y datos de demo | `adapters/outbound/llm/`, `adapters/outbound/catalogo/`, datos sembrados, guion de demo |

Compartido (se cambia por PR corto y avisando): `docs/contrato-api.yaml`, `domain/models.py`, `application/ports.py`.

Si el Dev 4 no se suma: Jose toma el orquestador conversacional, James el catálogo y los datos sembrados, y el adaptador MCP real se descarta. El pitch lo lleva el socio de James.

## Tareas por persona

Cada tarea es una rama y un PR. Están en orden.

### James — motor (`feat/motor-…`)

1. `motor-filtros`: filtros duros con sus razones (cupo, topes, categoría, marca, moneda). Pruebas primero.
2. `motor-coincidencia`: puntuador por reglas (requisitos, historial, preferencias).
3. `motor-veredicto`: control financiero + veredicto. Con esto `decidir()` está completo.
4. `motor-reparto`: `repartir(ingreso, plan)` con la prueba de que la suma cuadra al centavo.
5. `motor-jev`: puntuador por modelo de decisión detrás del puerto, con caché, tope de consultas y caída a reglas.

### Jose — backend (`feat/api-…`, `feat/belo-…`)

1. `belo-simulado`: `BeloGateway` en memoria con saldo, alcancías, mover, pagar idempotente.
2. `api-persistencia`: modelos SQLAlchemy y repositorios (agentes, operaciones, movimientos, finanzas).
3. `api-agentes`: crear agente, ver, cambiar reglas, asignar cupo.
4. `api-solicitudes`: caso de uso `solicitar_compra` (al inicio con un motor de mentira que siempre pide aprobación; luego se enchufa el real).
5. `api-aprobaciones`: aprobar y rechazar, con código, vencimiento, revalidación e idempotencia.
6. `api-finanzas`: plan de reparto, registrar ingreso, propuesta y su aprobación.

### Chiara — frontend (`feat/ui-…`)

Arranca contra respuestas de ejemplo del contrato; no espera al backend.

1. `ui-base`: estructura, navegación, cliente de la API con tipos del contrato, respuestas de ejemplo.
2. `ui-agente`: crear agente, cupo y reglas.
3. `ui-compra`: pedir compra; candidatos con % y razones; veredicto y explicación.
4. `ui-bandeja`: operaciones pendientes, «correo simulado» con el código, aprobar y rechazar, cuenta regresiva.
5. `ui-finanzas`: plan de reparto, registrar ingreso, propuesta de reparto, alcancías.
6. `ui-historial`: movimientos explicados.

### Dev 4 — agente y demo (`feat/agente-…`, `feat/catalogo-…`)

1. `catalogo-simulado`: JSON con ~40 productos (electrónica y componentes), incluidos casos trampa: uno casi igual pero incompatible, uno con instrucciones en el título, uno de marca vetada.
2. `agente-explicador`: explicaciones por plantilla a partir de las razones; después, versión con modelo que solo mejora la redacción.
3. `agente-orquestador`: `/chat` que convierte lenguaje natural en una solicitud usando los mismos casos de uso.
4. `demo-datos`: datos sembrados para la historia de `ideas.md` y un comando para reiniciar la demo.
5. `demo-guion`: guion del pitch y de la demo; video de respaldo.
6. Extra: `belo-mcp`, adaptador real de solo consulta.

## Fases

| Fase | Duración | Qué debe quedar | Señal de que terminó |
|---|---|---|---|
| 0 · Base | hecha | Repo, estructura, contrato, CI, documentación | Todos clonan y corren las verificaciones en verde |
| 1 · En paralelo | 8–10 h | Cada quien avanza sus tareas 1 a 3 | Motor completo con pruebas; API responde con datos reales; UI navegable con ejemplos |
| 2 · Integración | 3–4 h | UI ↔ API ↔ motor ↔ Belo simulado | Una compra aprobada y un reparto aprobado, de punta a punta, en el navegador |
| 3 · Demo y pitch | 3–4 h | Datos sembrados, guion, video de respaldo, README final | Tres personas distintas hacen la demo sin ayuda |
| Extras | si sobra | Jev en vivo, MCP real de consulta, conversión de monedas, compras recurrentes, despliegue | — |

**Punto de control al final de la fase 1:** 15 minutos en Discord. Cada quien muestra lo suyo funcionando. Si algo va atrasado, se recorta alcance ahí, no al final.

## Qué se recorta primero si falta tiempo

1. `/chat` (queda el formulario).
2. Modelo de decisión en vivo (queda el puntuador por reglas).
3. Pantalla de plan de reparto editable (queda un plan sembrado).
4. Modo automático en la UI (queda la aprobación).

Lo que **no** se recorta: una compra y un reparto completos, con reglas, aprobación y explicación. Eso es el reto.

## Cómo usar los agentes de IA

- Antes de pedirle código a tu agente, dale `AGENTS.md`: ahí está el contexto del reto, la arquitectura y las reglas.
- Pídele una tarea de la lista, no «haz el backend». Una tarea, una rama, un PR.
- En `domain/`, pídele primero la prueba y luego el código.
- Revisa lo que genera antes de abrir el PR. Quien abre el PR responde por ese código.
- Si tu agente quiere tocar una carpeta de otra persona, detente y avisa.
