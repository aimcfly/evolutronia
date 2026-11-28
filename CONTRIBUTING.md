# Cómo trabajamos

Somos 4 personas, cada una con sus agentes de IA, contra el reloj. Estas reglas existen para que nadie pise a nadie y `main` siempre se pueda mostrar.

## Preparar tu máquina (una vez)

```bash
git clone https://github.com/aimcfly/evolutronia.git
cd evolutronia
pip install pre-commit        # o: uv tool install pre-commit
pre-commit install            # desde aquí ningún commit pasa sin lint ni escaneo de secretos
```

Opcional, si tienes [gitleaks](https://github.com/gitleaks/gitleaks) instalado: `cp .githooks/pre-push .git/hooks/pre-push` bloquea el push directo a `main` y escanea secretos antes de subir. Sin gitleaks ese hook no deja subir nada, así que no lo copies si no lo tienes.

### Cuida tu máquina y tus datos

Trabajamos entre personas que apenas nos conocemos, en un repo público:

- Sube solo archivos de este proyecto. Nada de otras carpetas de tu computador.
- Usa el correo privado de GitHub en tus commits: `git config user.email "ID+usuario@users.noreply.github.com"` (lo ves en GitHub → Settings → Emails).
- Revisa un PR antes de correr su código, sobre todo si cambia `package.json`, `pyproject.toml`, `.github/`, `.pre-commit-config.yaml`, `.claude/` o `AGENTS.md`. Una dependencia nueva se justifica en el PR.
- No pegues claves ni datos de tu cuenta de Belo en Discord, en issues ni en PR.

Si vas a usar claves (son opcionales), crea un archivo `.env` en la raíz con las variables de `docs/configuracion.md`. El `.env` nunca se sube.

Luego sigue `backend/README.md` o `frontend/README.md` según tu parte.

## Ramas

- `main` está protegida: solo entra código por pull request aprobado y con CI en verde.
- Cada tarea sale de `main` en una rama corta: `tipo/área-tema`.

| Tipo | Para qué | Ejemplo |
|---|---|---|
| `feat/` | Funcionalidad nueva | `feat/motor-embudo`, `feat/api-aprobaciones`, `feat/ui-bandeja` |
| `fix/` | Arreglo | `fix/api-codigo-vencido` |
| `docs/` | Solo documentación | `docs/guion-demo` |
| `chore/` | Configuración, CI, dependencias | `chore/ci-cache` |

Áreas: `motor`, `api`, `ui`, `agente`, `belo`, `catalogo`, `docs`, `ci`.

- Una rama = una tarea = un PR. Vida máxima: unas horas.
- Antes de abrir el PR, ponte al día: `git fetch origin && git rebase origin/main` (o `git merge origin/main` si prefieres).
- Nunca `push --force` sobre ramas de otra persona ni sobre `main`.

## Worktrees: solo si corres varios agentes a la vez

Entre personas no hacen falta: cada quien tiene su clon. Sirven cuando **tú** quieres dos agentes trabajando en paralelo en tu máquina; cada uno necesita su carpeta y su rama:

```bash
git worktree add ../evolutronia-motor -b feat/motor-embudo origin/main
git worktree add ../evolutronia-catalogo -b feat/catalogo-simulado origin/main
git worktree list
git worktree remove ../evolutronia-motor      # cuando el PR ya se fusionó
```

Cada worktree necesita su propia instalación (`uv sync` / `npm install`) y su `.env`.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/) en español, en presente:

```
feat(motor): rechaza la compra si supera el cupo disponible
fix(api): el código de aprobación vence a los 15 minutos
test(motor): cubre el umbral de coincidencia
docs(contrato): agrega el endpoint de movimientos
```

Commits pequeños y frecuentes. Sin claves, sin `.env`, sin datos reales de personas.

## Pull requests

- Pequeños: idealmente menos de 300 líneas. Si crece, pártelo.
- Título con el mismo formato de los commits. En la descripción: qué hace, cómo probarlo y, si toca la UI, una captura.
- **Chiara aprueba**; los PR de Chiara los aprueba James.
- **Excepción:** si el PR toca CI, hooks o las instrucciones de los agentes (lista en `.github/CODEOWNERS`), además necesita la aprobación de James. GitHub lo pide solo. Si puedes, deja esos cambios en un PR aparte para no frenar el resto. Si a los 30 minutos nadie lo revisó, avisa en Discord.
- Se fusiona con **squash**. CI en verde es obligatorio.
- Cada quien toca sus carpetas (ver `docs/plan-equipo.md`). Si necesitas cambiar algo de otra persona, avísale antes.

## El contrato es de todos

`docs/contrato-api.yaml` y `backend/src/evolutronia/domain/models.py` son lo único compartido. Se cambian con un PR propio, corto, avisando en Discord: front y back dependen de ellos.

## Antes de pedir revisión

```bash
cd backend  && uv run ruff check . && uv run ruff format --check . && uv run pytest
cd frontend && npm run check
```

## Reglas que no se negocian

1. Los límites de plata se validan en código (`domain/`), nunca en un prompt.
2. El modelo propone; solo un caso de uso ejecuta, y revalida todo antes de mover plata.
3. Toda la plata en centavos enteros. Nunca `float`.
4. Ninguna clave ni dato real de usuarios en el repo.
5. En `domain/`, primero la prueba y después el código.
