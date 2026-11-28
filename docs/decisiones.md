---
tipo: decision
estado: vigente
actualizado: 2026-11-28
tags: [decisiones]
---

# Decisiones

Una línea por decisión: qué, por qué y qué la haría cambiar. Las del equipo se tomaron en la reunión del 28-nov-2026; las marcadas como propuesta las puede corregir cualquiera por PR.

| # | Decisión | Por qué | Cambiaría si… | Origen |
|---|---|---|---|---|
| 1 | Backend en Python + FastAPI (cambió de Flask el 28-nov), frontend en React | Python es lo que la mayoría maneja; FastAPI valida datos y genera la documentación OpenAPI, que encaja con el contrato primero | — | Equipo |
| 2 | Arquitectura hexagonal | La pidió el equipo; además deja cambiar el Belo simulado por el real sin tocar el núcleo | — | Equipo |
| 3 | Un solo agente, un solo comercio simulado, cupo de ejemplo US$100 | Alcance realista para el plazo | sobra tiempo | Equipo |
| 4 | Discord como único canal | Evitar trabajar en dos sitios | — | Equipo |
| 5 | Chiara aprueba los PR | Acordado en la reunión | — | Equipo |
| 6 | El producto es un ciclo: ingreso → reparto en alcancías → cupo del agente → compra → historial | Une las ideas de Chiara, James y Jose en vez de escoger una; usa productos que Belo ya tiene | el equipo prefiere acotar a solo compras | Propuesta |
| 7 | Por defecto toda compra pide aprobación; el modo automático es opcional y con tope propio | El reto excluye agentes «sin límites ni aprobación». El cupo solo no basta | — | Propuesta |
| 8 | El reparto de ingresos siempre pide aprobación | Mueve plata entre cuentas de la persona: es una «operación importante» | — | Propuesta |
| 9 | Toda la plata en centavos enteros | Los decimales de punto flotante pierden centavos | — | Propuesta |
| 10 | `BeloGateway` simulado en el MVP; MCP real como extra | La cuenta real tiene plata real; el reto acepta datos simulados; la demo no debe depender de la red | Belo da un entorno de pruebas | Propuesta |
| 11 | SQLite con SQLAlchemy | Cero instalación; pasa a Postgres cambiando la URL | se despliega con varios usuarios | Propuesta |
| 12 | Todo modelo detrás de un puerto y con alternativa sin modelo | La demo corre sin claves; cada quien usa las suyas | — | Propuesta |
| 13 | Un modelo nunca decide montos ni el veredicto | Seguridad y explicabilidad; ver `motor-decisiones.md` | — | Propuesta |
| 14 | Contrato OpenAPI antes que el código | Permite a 4 personas trabajar en paralelo | — | Propuesta |
| 15 | Sin login; la versión pública (Demo URL) corre en modo demostración | El reto pide un enlace de demo. Los datos son simulados y el modo demostración no usa claves: no hay plata, datos reales ni créditos que proteger | se conecta el MCP real o datos de alguien | Propuesta |
| 16 | Frontend con oxlint (viene en la plantilla actual de Vite) en vez de ESLint | Es el estándar de la plantilla y es más rápido | hace falta una regla que solo tenga ESLint | Propuesta |
| 17 | Las pruebas no corren en el hook de commit del backend; sí en CI y con un comando | Cada quien instala Python distinto (uv, venv); un hook que dependa de eso se rompe | todos usan uv | Propuesta |
| 18 | La transcripción y los PDF del reto no se suben | Tienen correos y conversación personal; el repo es público | — | Propuesta |

| 19 | En la UI y el pitch, comprar sin pedir permiso se llama «autorización previa» | Belo ya tiene un producto llamado «Compra automática» (ahorro programado); usar el mismo nombre confunde al jurado | — | Propuesta |

| 20 | Jev activo en la versión pública, con tope diario; la clave de Claude no | Jev es parte de lo que se muestra y cuesta fracciones de centavo; con tope, el peor abuso no cuesta nada relevante | aparece abuso o el costo real es otro | Propuesta |
| 21 | Las novedades de GitHub (PR, revisiones, CI) llegan a Discord por la integración nativa de GitHub | Cero código y sin dar acceso de lectura al servidor a nadie | el equipo pide más | Propuesta |
| 22 | Un solo agente con dos skills: compras y ventas | Acordado con el asesor; la venta genera el ingreso que alimenta reparto y compras: una sola historia | — | Propuesta |
| 23 | Ventas con pago anticipado, no contraentrega; sin pago confirmado por webhook firmado no hay despacho | Elimina el riesgo de rechazo y el fraude del comprobante falso | — | Propuesta |
| 24 | Todo lo de Belo, la tienda y Dropi se simula con la forma de las APIs que Belo publica, y la demo lo dice («Belo simulado») | No hay acceso a las APIs antes de la entrega; decirlo protege la credibilidad ante el jurado | Belo da acceso de pruebas | Propuesta |
| 25 | Precio con Belo como descuento, nunca como recargo al otro medio; el otro medio se mantiene | En algunos países el recargo está regulado; no se pierde la venta de quien no quiere descargar nada | — | Propuesta |
| 26 | El agente se usa desde el chat de la app; WhatsApp queda en el pitch | WhatsApp Business pide aprobación de Meta y no sale antes de la entrega | sobra tiempo para una pantalla estilo chat | Propuesta |
| 27 | Las reglas del agente incluyen una lista de comercios vinculados; nunca compra fuera de ella | Pedido de James: el agente compra solo donde la persona lo autorizó | — | Propuesta |

## Fases que se omiten y por qué

- **ADR y PRD formales completos:** es una hackatón de pocos días; el PRD corto y esta tabla cumplen ese papel.
- **Ataque simulado completo:** se reemplaza por una revisión de seguridad de la versión pública antes de compartir el enlace (decisión 15). Si algún día maneja datos o plata reales, se hace el ataque simulado completo.
