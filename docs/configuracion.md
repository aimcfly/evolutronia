# Configuración

Todo funciona **sin ninguna clave**: el agente usa el modo formulario, el puntuador por reglas y el Belo simulado. Las claves solo activan extras.

Crea un archivo `.env` en la raíz del repo (está en `.gitignore`; el repo es público, así que nunca se sube):

| Variable | Para qué | Por defecto |
|---|---|---|
| `ANTHROPIC_API_KEY` | Modelo conversacional del agente y redacción de explicaciones | vacío → modo formulario y explicaciones por plantilla |
| `JEV_API_KEY` | Modelo de decisión para requisitos difusos | vacío → puntuador por reglas |
| `CLEF_API_KEY` | Segunda opinión del modelo de decisión | vacío → no se usa |
| `DATABASE_URL` | Base de datos | `sqlite:///evolutronia.db` |
| `BELO_ADAPTADOR` | `simulado` o `mcp` | `simulado` |

Cada persona usa sus propias claves. No se comparten por Discord ni por WhatsApp.
