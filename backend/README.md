# Backend — Evolutronia

Python 3.12 + FastAPI + SQLAlchemy, arquitectura hexagonal. Dueños: Jose (HTTP, persistencia, Belo simulado), James (dominio y motor), Fernanda (agente, catálogo, explicador, Dropi simulado).

```bash
# con uv (recomendado)
uv sync
uv run uvicorn evolutronia.adapters.inbound.http.app:app --reload   # http://127.0.0.1:8000/api/health · documentación en /docs
uv run ruff check . && uv run ruff format --check . && uv run pytest             # lo mismo que corre CI

# sin uv
python -m venv .venv && .venv\Scripts\activate    # en macOS/Linux: source .venv/bin/activate
pip install -e . --group dev
```

## Dónde va cada cosa

| Carpeta | Qué contiene | Regla |
|---|---|---|
| `src/evolutronia/domain/` | Entidades, motor de decisiones, control financiero | Sin FastAPI, sin SQL, sin red. Con pruebas primero |
| `src/evolutronia/application/` | Puertos (`ports.py`) y casos de uso | Recibe puertos, nunca adaptadores concretos |
| `src/evolutronia/adapters/inbound/http/` | FastAPI | Solo traduce HTTP ↔ casos de uso |
| `src/evolutronia/adapters/outbound/` | Base de datos, Belo, catálogo, modelos | Uno por puerto |

La plata va siempre en centavos enteros (`Dinero`). Nunca `float`.
