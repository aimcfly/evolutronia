---
tipo: referencia
estado: vigente
actualizado: 2026-11-28
tags: [configuracion]
---

# Configuración

Todo funciona **sin ninguna clave**: el agente usa el modo formulario, el puntuador por reglas y el Belo simulado. Las claves solo activan extras.

Crea un archivo `.env` en la raíz del repo (está en `.gitignore`; el repo es público, así que nunca se sube):

| Variable | Para qué | Por defecto |
|---|---|---|
| `ANTHROPIC_API_KEY` | Modelo conversacional del agente y redacción de explicaciones | vacío → modo formulario y explicaciones por plantilla |
| `TYPESAFE_API_KEY` | Clave de Jev, el modelo de decisión para requisitos difusos | vacío → puntuador por reglas |
| `JEV_MODO` | `apagado` o `activo`. Aunque haya clave, no se consulta si está apagado | `apagado` |
| `JEV_TOPE_DIARIO` | Máximo de llamadas a Jev por día (luego el motor sigue por reglas) | `200` |
| `EVOLUTRONIA_DEMO` | `1` = modo demostración: arranca con el mes de ejemplo cargado (`application/demo.py`) y habilita `POST /api/demo/reiniciar` | vacío (apagado) |
| `EVOLUTRONIA_DEMO_TOKEN` | Clave para `POST /api/demo/reiniciar` (encabezado `X-Demo-Token`). Sin clave, el reinicio no existe | vacío |
| `EVOLUTRONIA_ORIGENES` | Orígenes que pueden llamar a la API (CORS), separados por coma. Ej.: `https://demo.tudominio.com` | vacío (sin CORS) |
| `DATABASE_URL` | Base de datos | `sqlite:///evolutronia.db` |
| `BELO_ADAPTADOR` | `simulado` o `mcp` | `simulado` |

Cada persona usa sus propias claves. No se comparten por Discord ni por WhatsApp.
