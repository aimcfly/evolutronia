---
tipo: diseño
estado: vigente
actualizado: 2026-11-28
tags: [arquitectura]
---

# Arquitectura

Monorepo con arquitectura hexagonal (puertos y adaptadores).

## La regla central

**Los límites de plata viven en código determinista, nunca en el modelo.** El modelo conversa y redacta. No decide montos, no aprueba y no ejecuta.

```
                    ┌──────────── frontend (React) ────────────┐
                    │ reglas · pedir compra · aprobar · historial │
                    └───────────────────┬──────────────────────┘
                                        │ HTTP  (docs/contrato-api.yaml)
                    ┌───────────────────▼──────────────────────┐
                    │        adapters/inbound/http (Flask)      │
                    └───────────────────┬──────────────────────┘
                    ┌───────────────────▼──────────────────────┐
                    │      application: casos de uso + puertos  │
                    │  ┌────────────────────────────────────┐  │
                    │  │ domain: modelos · motor de decisión │  │
                    │  │         control financiero          │  │
                    │  └────────────────────────────────────┘  │
                    └──┬────────┬────────┬─────────┬────────┬──┘
                 BeloGateway Catalogo Puntuador Explicador Repositorios
                       │        │        │         │        │
                  simulado|mcp  JSON  reglas|Jev  plantilla|LLM  SQLAlchemy
```

Las dependencias apuntan hacia adentro: `domain` no importa nada del proyecto; `application` importa `domain`; los adaptadores importan `application` y `domain`.

## Carpetas

```
backend/src/evolutronia/
├─ domain/
│  ├─ models.py              # vocabulario común (ya existe)
│  ├─ motor_decision.py      # el embudo de compras
│  ├─ reparto.py             # reparto de un ingreso por prioridad
│  └─ control_financiero.py  # cómo va el mes
├─ application/
│  ├─ ports.py               # puertos (ya existe)
│  └─ use_cases/             # un archivo por caso de uso
└─ adapters/
   ├─ inbound/http/          # Flask: app.py + un blueprint por recurso
   └─ outbound/
      ├─ persistence/        # SQLAlchemy
      ├─ belo/               # simulado.py, mcp.py
      ├─ catalogo/           # json_simulado.py + datos
      ├─ puntuador/          # reglas.py, modelo_decision.py
      └─ llm/                # explicador y orquestador conversacional
frontend/src/
├─ lib/                      # utilidades (dinero.ts ya existe)
├─ api/                      # cliente del contrato
└─ pantallas/                # una carpeta por pantalla
```

## El motor de decisiones

Función pura: `decidir(agente, solicitud, candidatos, situacion) -> Decision`. Es un embudo y cada paso deja una `Razon` con código estable y texto para la persona. El mapa completo, con cuándo se consulta a un modelo de decisión, está en [`motor-decisiones.md`](motor-decisiones.md).

| Paso | Qué revisa | Si falla |
|---|---|---|
| 1. Filtros duros | Cupo disponible, tope por compra, presupuesto de la solicitud, categoría permitida, marca vetada, moneda | El producto se descarta. Si no queda ninguno: `RECHAZAR` |
| 2. Coincidencia | % de requisitos que cumple el producto (lo calcula el `Puntuador`) | Bajo el umbral: nunca se ejecuta solo |
| 3. Control financiero | ¿La compra deja descubiertas las obligaciones del mes? | `PEDIR_APROBACION`, con el motivo |
| 4. Veredicto | Modo automático activo, monto ≤ tope automático, coincidencia ≥ umbral | Si algo no se cumple: `PEDIR_APROBACION` |

`EJECUTAR` solo sale cuando todo lo anterior se cumple. Ante la duda, pide aprobación.

## El reparto de ingresos

Función pura: `repartir(ingreso, plan) -> PropuestaReparto`. Recorre el plan en orden de prioridad; a cada alcancía le asigna lo que pide (monto fijo o porcentaje del ingreso) o lo que quede si no alcanza, y deja una `Razon` por renglón. Lo que sobra queda libre en el saldo principal. Nunca reparte más de lo que entró.

La propuesta genera una `Operacion` de tipo `REPARTO`, que sigue el mismo camino de aprobación que una compra.

## Flujo de una compra

1. `POST /solicitudes` → el caso de uso busca en el `Catalogo`, puntúa, llama al motor y pide la explicación.
2. Si el veredicto es `PEDIR_APROBACION`, crea una `Operacion` pendiente con código de un solo uso y vencimiento de 15 minutos.
3. `POST /operaciones/{id}/aprobar` → el caso de uso **vuelve a validar** cupo y reglas (pudieron cambiar), llama a `BeloGateway.pagar` y agrega el `Movimiento`.
4. Si el veredicto es `EJECUTAR`, pasa directo por el mismo caso de uso de ejecución, con la misma revalidación.

El pago es idempotente por `clave_idempotencia`: aprobar dos veces produce un solo movimiento.

## Dónde entra la IA

| Pieza | Qué hace | Qué no puede hacer |
|---|---|---|
| Orquestador conversacional | Convierte «necesito un cargador…» en una `SolicitudCompra` | Ejecutar pagos, cambiar reglas |
| Puntuador por modelo de decisión | Responde preguntas cerradas: «¿este producto cumple el requisito X?» | Decidir el veredicto |
| Explicador | Redacta en lenguaje simple a partir de las razones | Cambiar cifras: salen de la `Decision` |

Todo tiene alternativa sin modelo (formulario, reglas, plantilla), así la demo no depende de claves ni de red.
