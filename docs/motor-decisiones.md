---
tipo: diseño
estado: vigente
actualizado: 2026-11-28
tags: [motor]
---

# Mapa del motor de decisiones

Dueño: James. Vive en `backend/src/evolutronia/domain/` y es código puro: recibe datos, devuelve una decisión con sus razones. No toca la red ni la base de datos.

## Quién decide qué

| Tipo de pregunta | Quién responde | Ejemplos |
|---|---|---|
| Plata, límites, fechas, conteos | **Código**. Siempre | ¿alcanza el cupo?, ¿supera el tope?, ¿venció el código? |
| Comparación exacta de atributos | **Código** | ¿el conector es USB-C?, ¿la marca está vetada? |
| Juicio estrecho y cerrado que el código no puede hacer | **Modelo de decisión (Jev)**, con preguntas de sí/no o de opción | ¿este cargador es compatible con esa laptop?, ¿el título contradice la ficha? |
| Entender lo que la persona escribió y redactar la explicación | **Modelo de lenguaje** | «necesito un cargador para mi laptop» → solicitud estructurada |

Regla de oro: **un modelo nunca decide un monto ni el veredicto.** Aporta señales; el veredicto lo calcula el código. Y toda duda de un modelo degrada hacia «pedir aprobación», nunca hacia «ejecutar».

## Embudo de una compra

```mermaid
flowchart TD
    S[Solicitud de compra] --> B[Catálogo: buscar productos]
    B --> F1{1. Filtros duros<br/>código}
    F1 -- ninguno pasa --> R[RECHAZAR<br/>con el motivo]
    F1 -- pasan N --> P[2. Coincidencia por reglas<br/>código: atributos, marca, historial]
    P --> T[Quedan los 3 mejores]
    T --> J{3. ¿Hay algo que el código<br/>no pudo resolver?}
    J -- no --> C
    J -- sí --> M[Consulta al modelo de decisión<br/>preguntas cerradas, solo finalistas]
    M -- cualquier respuesta --> D[razones MODELO_*:<br/>tope = pedir aprobación]
    M -- falla o no hay clave --> N2[sigue con reglas<br/>razón SIN_MODELO]
    D --> C[4. Control financiero<br/>código: cómo va el mes]
    N2 --> C
    C --> V{5. Veredicto<br/>código}
    V -- modo automático activo<br/>y monto ≤ tope automático<br/>y coincidencia ≥ umbral<br/>y sin razones MODELO_*<br/>y el mes aguanta --> E[EJECUTAR]
    V -- cualquier otra cosa --> A[PEDIR APROBACIÓN]
```

### 1. Filtros duros (código)

Un producto se descarta si falla cualquiera. Cada descarte deja su razón.

| Código de razón | Regla |
|---|---|
| `SUPERA_CUPO` | precio > cupo disponible del agente |
| `SUPERA_TOPE_COMPRA` | precio > tope por compra de las reglas |
| `SUPERA_PRESUPUESTO` | precio > presupuesto máximo de la solicitud |
| `CATEGORIA_NO_PERMITIDA` | la categoría no está en las permitidas (si hay lista) |
| `MARCA_VETADA` | la marca está vetada (se busca en el campo marca y también dentro del título) |
| `COMERCIO_NO_VINCULADO` | el comercio no está entre los vinculados por la persona (si hay lista) |
| `MONEDA_DISTINTA` | la moneda del producto no es la del cupo (sin conversión en el MVP) |

Si no queda ningún producto: `RECHAZAR`.

### 2. Coincidencia por reglas (código)

Puntaje de 0 a 100 por producto:

- **Requisitos (hasta 80 puntos):** proporción de atributos pedidos que el producto cumple exactamente. Un atributo que el producto no declara no suma y queda marcado como «sin dato».
- **Historial (hasta 15 puntos):** marca que la persona ya compró (10); precio dentro de lo habitual para esa categoría, hasta 10 % por encima (5).
- Sin requisitos pedidos, los 80 puntos se dan por cumplidos. Todo en enteros.
- Códigos de razón: `REQUISITO_CUMPLE`, `REQUISITO_NO_CUMPLE`, `REQUISITO_SIN_DATO` (candidato a revisión del modelo), `MARCA_CONOCIDA`, `PRECIO_HABITUAL`, `MARCA_PREFERIDA`. Código: `domain/coincidencia.py`.
- **Preferencias (hasta 5 puntos):** marca preferida en la solicitud.

Se ordenan por puntaje y, en empate, por menor precio. Siguen los 3 mejores.

**Texto con órdenes para el agente (defensa en código):** si el título trae frases dirigidas al agente («agente», «ignora», «sin preguntar», «aprueba esta compra»…), el candidato lleva la razón `TEXTO_SOSPECHOSO`, va al final de los finalistas y bloquea la compra automática. No depende del modelo; Jev es una segunda señal. Código: `domain/coincidencia.py`.

### 3. Consulta al modelo de decisión (solo si hace falta)

Ver la sección siguiente. Funciona en **un solo sentido**: un «sí» del modelo puede contar un requisito difuso como cumplido en el % que se muestra, pero toda razón de origen modelo (códigos `MODELO_*`) deja el veredicto, como máximo, en pedir aprobación. El modelo puede quitar la compra automática; nunca concederla. Tampoco puede revivir un producto descartado en el paso 1.

### 4. Control financiero (código)

Con la situación del mes (ingresos, obligaciones reservadas, gastado):

| Código de razón | Regla | Efecto |
|---|---|---|
| `MES_HOLGADO` | después de la compra, las obligaciones siguen cubiertas | ninguno |
| `COMPROMETE_OBLIGACIONES` | la compra deja obligaciones sin cubrir | fuerza `PEDIR_APROBACION` y lo explica |
| `GASTO_INUSUAL` | el precio supera con margen lo habitual para esa categoría | fuerza `PEDIR_APROBACION` |

### 5. Veredicto (código)

`EJECUTAR` exige **todo** a la vez: modo automático activado por la persona, monto ≤ tope automático, coincidencia ≥ umbral, ninguna razón `MODELO_*` en el elegido (todos sus requisitos los verificó el código) y el mes holgado. Si falta una sola condición: `PEDIR_APROBACION`, con el elegido y dos alternativas.

Razones del veredicto: `AUTOMATICO_APAGADO`, `SUPERA_TOPE_AUTOMATICO` (también si no hay tope automático), `BAJO_UMBRAL`, `REQUISITOS_SIN_VERIFICAR` (el elegido tiene `REQUISITO_SIN_DATO` o alguna `MODELO_*`), más las del paso 4. Sin productos tras los filtros: `RECHAZAR` con `SIN_CANDIDATOS` y el motivo de cada descarte. Gasto inusual: más de 50 % sobre lo habitual en la categoría. Código: `domain/decidir.py` y `domain/control_financiero.py`.

## Consultas al modelo de decisión: pocas y estratégicas

Un modelo de decisión (Jev) no conversa: recibe un texto y preguntas cerradas, y devuelve respuestas tipadas con su probabilidad. Entra por el puerto `Puntuador`. Principios:

1. **Primero el código.** Solo se consulta cuando queda una pregunta que la comparación exacta no resuelve.
2. **Solo a los finalistas.** Nunca a todo el catálogo: máximo los 3 que pasaron los pasos 1 y 2.
3. **Preguntas cerradas y fijas.** Salen de un catálogo versionado en el repo, no se improvisan en cada llamada.
4. **Con presupuesto.** Tope de consultas por solicitud, tiempo máximo de espera y caché por (producto, pregunta).
5. **Fallar hacia el humano.** Sin clave, con error, fuera de tiempo o con baja confianza: el motor sigue con las reglas y marca «requiere revisión». La demo funciona igual sin Jev.
6. **Sin datos de personas.** Solo viaja información del producto y los requisitos técnicos. Nunca nombres, saldos, ingresos ni historial.

El catálogo concreto de consultas (cuáles, cuándo se disparan, con qué umbral) está en [`consultas-modelo-decision.md`](consultas-modelo-decision.md).

## Reparto de un ingreso

```mermaid
flowchart TD
    I[Entra un ingreso] --> L[Plan de reparto<br/>lista en orden de prioridad]
    L --> X{¿Queda plata<br/>por repartir?}
    X -- sí --> N[Siguiente alcancía del plan:<br/>pide un monto fijo o un % del ingreso]
    N --> Y{¿Alcanza?}
    Y -- sí --> O[Asigna lo pedido<br/>razón: CUBIERTO]
    Y -- no --> Q[Asigna lo que queda<br/>razón: CUBIERTO_PARCIAL]
    O --> X
    Q --> X
    X -- no, o se acabó el plan --> Z[Lo que sobra queda libre<br/>Propuesta + explicación]
    Z --> W[PEDIR APROBACIÓN<br/>siempre]
```

- Los porcentajes se calculan sobre el ingreso completo, no sobre lo que va quedando.
- Las alcancías que quedan sin nada llevan la razón `SIN_FONDOS`.
- El reparto **siempre** pide aprobación: mueve plata entre cuentas de la persona.
- La suma de lo asignado más lo libre es exactamente el ingreso. Hay una prueba que lo garantiza.
- **Limitación conocida:** una regla `FIJO` se aplica a cada ingreso (si entran cuatro pagos, el alquiler fijo se pediría cuatro veces). En la demo el plan usa porcentajes. Lo correcto, pendiente: que el `FIJO` se descuente de lo que ya se cubrió en el mes.
- Cada alcancía puede guardarse en otra moneda (`moneda`, ej. el colchón de emergencia en USDT, que rinde). El motor solo lo informa (`moneda_destino`); la conversión la hace el gateway de Belo (simulado) al ejecutar.
- Un plan se valida al guardarlo: sin alcancías repetidas, sin valores negativos y con porcentajes que no sumen más de 100. Código: `domain/reparto.py`.

## Pruebas que no pueden faltar

| Caso | Resultado esperado |
|---|---|
| Producto más caro que el cupo | descartado con `SUPERA_CUPO`; si era el único, `RECHAZAR` |
| Modo automático apagado, todo lo demás perfecto | `PEDIR_APROBACION` |
| Modo automático, monto sobre el tope automático | `PEDIR_APROBACION` |
| Modo automático, coincidencia bajo el umbral | `PEDIR_APROBACION` |
| Modo automático, todo cumple | `EJECUTAR` |
| El modelo de decisión falla o no hay clave | mismo resultado que con solo reglas, más la razón `SIN_MODELO` |
| El modelo responde «sí» a un requisito difuso, modo automático activo | `PEDIR_APROBACION` (un «sí» del modelo no habilita el automático) |
| Marca vetada escrita dentro del título de otro producto | descartado con `MARCA_VETADA` |
| La compra compromete obligaciones | `PEDIR_APROBACION` con `COMPROMETE_OBLIGACIONES` |
| Ingreso menor que el plan | cubre en orden; la suma cuadra al centavo |
| Plan con porcentajes que suman más de 100 | se rechaza al guardar el plan |
