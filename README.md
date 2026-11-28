# Evolutronia

**El agente que ordena tu plata y compra sin poder pasarse.**
Proyecto del equipo Evolutronia para la Hackathon 30X, reto Belo «Banca agéntica».

Cuando te entra un pago, el agente propone cómo repartirlo en tus alcancías de Belo, por orden de prioridad: alquiler, impuestos, emergencia. Una de esas alcancías es el **cupo del agente**: con esa plata, y solo con esa, busca, compara y compra lo que le pidas. Tú pones las reglas, apruebas con un código y recibes una explicación de cada movimiento.

> El límite no es una promesa del modelo: es un saldo separado que se agota.

## Estado

En construcción. Hoy existen la base del repo, el contrato de la API, los modelos del dominio y la documentación. Las funcionalidades se están desarrollando.

## Cómo cumple el reto

| Exigencia | Respuesta |
|---|---|
| Reglas claras | Plan de reparto, cupo en una alcancía y reglas del agente, validadas en código |
| Control humano | Aprobación con código por defecto; modo automático opcional y con tope |
| Transparencia | Cada movimiento explica qué se hizo, por qué y con cuánta plata |
| Datos | Simulados, imitando los productos de Belo. Sin datos reales de usuarios |

## Empezar

```bash
git clone https://github.com/aimcfly/evolutronia.git
cd evolutronia

# backend  → http://127.0.0.1:5000/api/health
cd backend && uv sync
uv run flask --app evolutronia.adapters.inbound.http.app:crear_app run --debug

# frontend → http://localhost:5173
cd frontend && npm install && npm run dev
```

No hace falta ninguna clave. Detalle en [`backend/README.md`](backend/README.md), [`frontend/README.md`](frontend/README.md) y [`docs/configuracion.md`](docs/configuracion.md).

## Documentación

| Documento | Para qué |
|---|---|
| [`docs/prd.md`](docs/prd.md) | Qué construimos y para quién |
| [`docs/ideas.md`](docs/ideas.md) | Cómo se unen las ideas del equipo y por qué puede ganar |
| [`docs/arquitectura.md`](docs/arquitectura.md) | Cómo está armado |
| [`docs/motor-decisiones.md`](docs/motor-decisiones.md) | El mapa del motor de decisiones |
| [`docs/consultas-modelo-decision.md`](docs/consultas-modelo-decision.md) | Cuándo y cómo se consulta a Jev |
| [`docs/contrato-api.yaml`](docs/contrato-api.yaml) | Contrato entre frontend y backend |
| [`docs/belo.md`](docs/belo.md) | Lo que sabemos de Belo y su MCP |
| [`docs/seguridad.md`](docs/seguridad.md) | Amenazas y reglas |
| [`docs/plan-equipo.md`](docs/plan-equipo.md) | Quién hace qué |
| [`docs/decisiones.md`](docs/decisiones.md) | Decisiones y su porqué |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Ramas, commits y PR |

## Equipo

James · Chiara · Jose · (cuarto integrante por confirmar)
