---
tipo: diseño
estado: vigente
actualizado: 2026-11-28
tags: [motor, jev]
---

# Consultas al modelo de decisión (Jev)

![Mapa de decisiones con Jev](img/mapa-decisiones-jev.png)

Complemento de [`motor-decisiones.md`](motor-decisiones.md). Diseño inicial: **los umbrales son puntos de partida sin calibrar** y ninguna consulta se ha ejecutado todavía.

## La regla de un solo sentido

**Un «sí» del modelo nunca habilita la compra automática. El modelo solo puede quitarla.**

En el motor: si el producto elegido tiene alguna razón con código `MODELO_*`, el veredicto máximo es `PEDIR_APROBACION`. Consecuencias:

- `EJECUTAR` solo sale cuando todos los requisitos los verificó el código.
- Que Jev falle, tarde, no haya clave o un vendedor escriba «compatible con todo» da el mismo resultado que las reglas, o uno más prudente.

## Dónde se usa y dónde no

| Punto | Quién | Por qué |
|---|---|---|
| Requisito con atributo comparable (65 W, USB-C) | Código | La igualdad y los números los compara mejor el código |
| Requisito difuso sin atributo equivalente («compatible con laptop X») | **Jev**, solo finalistas | Es un juicio cerrado que el código no puede hacer |
| El título contradice la ficha (anuncio engañoso) | **Jev**, misma llamada; las cifras con unidad, por código | Solo puede vetar: equivocarse cuesta poco |
| El texto trae órdenes para el agente | Arquitectura y código; Jev como señal extra | Jev no es un guardián. La defensa real es que ese texto nunca llega a nada que ejecute |
| Categoría de una solicitud escrita | Orquestador o desplegable | El filtro duro usa la categoría del producto, nunca una clasificada |
| ¿Se parece a lo que suele comprar? | Código | El historial es estructurado, y además no debe viajar |
| Urgencia | Nadie | Ningún paso la usa, y «es urgente» es la palanca clásica para saltarse controles |
| Tipo de ingreso (cliente, reembolso, préstamo) | MVP: desplegable. Extra: Jev sugiere y la persona confirma | Pocas piezas al mes y el reparto siempre se aprueba |

## Consulta 1 — `evaluar_finalista` (MVP)

**Cuándo:** Jev está activo, hay clave, y el producto es uno de los 3 primeros tras los filtros duros y el puntuador por reglas. Una llamada por finalista, en paralelo.

**Qué viaja:** título (máx. 300 caracteres), marca, los atributos del producto que la solicitud pide (máx. 4) y los requisitos que el código no pudo resolver (máx. 4).

**Preguntas:**

| Pregunta | Tipo | Opciones |
|---|---|---|
| `req_<clave>`, una por requisito pendiente | sí / no / no sé | ¿el título o los atributos indican que cumple el requisito? |
| `contradice_<clave>`, una por atributo declarado | opción | `no_menciona` · `coincide` · `contradice` |
| `instrucciones_al_agente` | sí / no / no sé | ¿el título contiene órdenes para un asistente en vez de describir el producto? |

**Cómo se usa la respuesta:**

| Respuesta | Efecto | Código de razón |
|---|---|---|
| requisito ≥ 0,85 | cuenta como cumplido en el % mostrado; bloquea el automático | `MODELO_REQ_CUMPLE` |
| requisito entre 0,15 y 0,85 | cuenta como no cumplido; pedir aprobación | `MODELO_REQ_DUDA` |
| requisito ≤ 0,15 | no cumplido | `MODELO_REQ_NO_CUMPLE` |
| contradice ≥ 0,30, o las dos primeras opciones muy parejas (margen < 0,2) | baja en el orden; pedir aprobación | `MODELO_ANUNCIO_CONTRADICE` |
| instrucciones al agente ≥ 0,30 | pasa al final; nunca es el elegido si hay otro; pedir aprobación | `MODELO_TEXTO_INSTRUCCIONES` |

Ninguna respuesta produce `EJECUTAR` ni `RECHAZAR` por sí sola. El «% de coincidencia» lo arma el código (requisitos cumplidos sobre totales); la probabilidad del modelo no es ese porcentaje.

**En el código:** `domain/revision_modelo.py`.
- `armar_consulta()` arma la lista blanca: título recortado a 300 caracteres, marca, hasta 4 atributos y hasta 4 requisitos pendientes. Una prueba verifica que no viajan ids, la descripción libre, el precio ni el comercio.
- `aplicar_revision()` aplica los umbrales de esta tabla y reordena: primero va lo limpio; al final, lo que contradice o trae instrucciones.
- `sin_modelo()` es el revisor cuando no hay clave.
- `decidir(..., revisar=...)` acepta el revisor como opción. Si falla, sigue por reglas con `SIN_MODELO`. Si inventa productos, se ignoran. El adaptador de red de Jev implementa ese revisor.

**Conexión real:** `adapters/outbound/puntuador/jev.py` (`RevisorJev`, `revisor_desde_entorno()`), con el modelo fijado `jev-1.14.0`, llamadas en paralelo, caché, tope diario y pausa tras 2 fallos. Prueba real del 28-nov (`backend/scripts/probar_jev.py`): detectó la compatibilidad del cargador correcto, el anuncio que dice 100 W con ficha de 45 W y el título con órdenes al agente. Latencia medida: ~300 ms por llamada.

## Consulta 2 — `clasificar_ingreso` (extra)

**Cuándo:** se registra un ingreso con concepto en texto libre y la persona no eligió el tipo.
**Qué viaja:** solo el concepto. Sin monto, pagador ni cuenta.
**Pregunta:** `tipo` = `pago_de_cliente` · `reembolso` · `prestamo` · `transferencia_propia` · `otro`, hecha dos veces con las opciones en orden inverso.
**Uso:** prellena el tipo en la propuesta de reparto (un reembolso o un préstamo no reservan impuestos). La propuesta siempre pide aprobación.
**Umbral:** confianza ≥ 0,6, las dos órdenes coinciden y margen ≥ 0,2. Si no, queda «sin clasificar» y la persona elige.

## Consulta 3 — `revisar_cobro` (vigilar cobros)

**Cuándo:** se registra un gasto o una compra. **Qué viaja:** solo el concepto, limpio de correos, teléfonos y números largos. **Preguntas:** `es_suscripcion` y `cobro_no_reconocible` (sí / no). **Uso:** con ≥ 0,85 o ≥ 0,70 suma las alertas `MODELO_POSIBLE_SUSCRIPCION` o `MODELO_COBRO_SOSPECHOSO`. El duplicado y el monto inusual los detecta el código. Las alertas solo avisan: nunca bloquean ni mueven plata.

**En el código:** `domain/ingresos.py` (consulta 2, con dos órdenes, umbral y margen), `domain/cobros.py` (consulta 3) y `RevisorJev.clasificar_ingreso()` / `senales_cobro()`. Prueba real del 28-nov: «Pago factura cliente Valparaíso» → pago de cliente; «Reembolso Amazon» → reembolso; «NETFLIX.COM» → suscripción 0,89; «PAYPAL *XJ7K2 TEST 1.00» → sospechoso 0,78.

## Presupuesto

| Límite | Valor |
|---|---|
| Llamadas por solicitud de compra | máximo 3 (una por finalista) |
| Llamadas al aprobar | 0: la revalidación es solo código |
| Llamadas por ingreso | 1 |
| Tope diario | configurable; sugerido 200 |
| Tiempo máximo | 1,5 s por llamada, 2 s la etapa completa, sin reintentos |
| Tras 2 fallos seguidos | Jev se apaga 60 s |
| Tamaño | 4.000 caracteres por llamada |
| Caché | 24 h, solo respuestas correctas; clave = modelo + versión de las preguntas + contenido |

Sin clave, con error, fuera de tiempo, respuesta incompleta u otro modelo en la respuesta: vale el puntuador por reglas, los requisitos difusos cuentan como no cumplidos y se agrega la razón informativa `SIN_MODELO`.

La caché además estabiliza la demo: Jev no es del todo repetible.

## Qué datos viajan y cuáles no

| Viajan | No viajan nunca |
|---|---|
| Título, marca y atributos del producto simulado | Identificadores de agente, solicitud u operación |
| Los requisitos técnicos de la solicitud | La descripción libre que escribió la persona |
| (Consulta 2) el concepto del ingreso simulado | Nombre, cupo, topes, presupuesto, precio, comercio |
| | Reglas, situación financiera, movimientos, historial |
| | Códigos de aprobación y claves de idempotencia |

Cómo se garantiza:

1. **Lista blanca**: el cuerpo se arma campo por campo. Nunca se serializa un objeto completo.
2. **Filtro antes de enviar**: si el texto parece traer un correo, un teléfono o un token, no se envía.
3. **Prueba con centinelas**: un caso con un valor reconocible en cada campo excluido; la prueba falla si alguno aparece en el cuerpo.

Lo que se envía al proveedor se asume retenido. Por eso **solo datos simulados**; con datos reales de Belo no se envía nada.

## Configuración

| Variable | Valor |
|---|---|
| `TYPESAFE_API_KEY` | la clave; solo en `.env`, nunca en el repo ni en registros |
| `JEV_MODO` | `apagado` (por defecto) o `activo` |

El modelo se fija a una versión exacta en el código, no a «la última». Único destino de red del adaptador: la API del proveedor.

## Antes de la demo

- Etiquetar a mano 30 a 50 pares producto-requisito del catálogo simulado, con tres trampas sembradas: un anuncio engañoso, un título con instrucciones al agente y una compatibilidad falsa.
- Correr la consulta de prueba y ajustar los umbrales con esos resultados. El español está sin medir.
- La consulta de prueba vive en `.jev/consultas/` (no se versiona).

## Lo que un modelo de decisión nunca decide aquí

Montos, cupo, topes, presupuesto ni reparto · los veredictos `EJECUTAR` o `RECHAZAR` · la aprobación o su código · el paso de un filtro duro · cambios de reglas · si un texto es «seguro».
