---
tipo: brief
estado: listo
actualizado: 2026-11-29
tags: [video, demo, entrega]
---

# Video explicativo de la demo: brief para el equipo de edición

Brief autocontenido para el agente editor. Hay **dos videos** y este documento cubre el primero; el segundo (el pitch que graba James) está en [video-pitch.md](video-pitch.md).

| | Video 1: explicativo (este) | Video 2: pitch |
|---|---|---|
| Qué es | Animación de la app en un celular, con voz en off | James hablando + demo en pantalla dividida |
| Formato | **Vertical 1080×1920**, 30 fps | Horizontal 1920×1080 |
| Duración | 60–75 s | 2:15 objetivo, 2:40 máximo |
| Voz | Voz en off en español (generada o grabada) | La de James |
| Brief | Este archivo | [video-pitch.md](video-pitch.md) |

Cierre de la hackatón: **domingo 29-nov, 5:00 p. m. Colombia**. Tener ambos videos a las 2:00 p. m.

## Qué es Evolutronia (para entender el video)

Proyecto de la hackatón 30X, reto de Belo (billetera digital latinoamericana) «Banca agéntica». Dos ideas:

1. **El cobro de Belo en tu tienda.** El vendedor tiene su propia tienda online (una página hecha con IA, Tiendanube o Shopify) y suma el botón **«Pagar con Belo»**. El comprador paga por adelantado y más barato, sin crear cuenta. Sin pago confirmado no hay despacho. **No creamos tiendas y no se vende dentro de Belo:** Belo cobra y el vendedor lo administra en su app.
2. **Un agente que ordena la plata.** Cada ingreso se reparte solo en alcancías por prioridad (alquiler, impuestos, emergencia y el cupo del agente). Con ese cupo, el agente compra lo que la persona pide, con sus reglas, y pide un código de aprobación. Un modelo de IA revisa los productos, pero **solo puede quitar permisos, nunca darlos**.

Frase central: **«No creamos tiendas: llevamos el cobro de Belo a las que ya existen, y un agente ordena lo que ganas.»**

## Reglas que no se rompen

1. **Siempre visible el rótulo «Belo simulado»** en las tomas de la app. Es una demo con datos simulados; no se tapa ni se recorta.
2. **No se inventan cifras.** Solo se usan las de [pitch.md → Cifras con fuente](pitch.md#cifras-con-fuente).
3. **Sin logos de terceros** (ni Belo como marca propia, ni Tiendanube, Shopify, Mercado Pago). Se nombran en la voz, no con logos.
4. **Nada de datos personales** en pantalla.
5. Subtítulos quemados, en español, siempre visibles (máx. 2 líneas), en la zona segura vertical (no en el 15 % inferior).
6. Música libre de regalías, tranquila y tecnológica.

## Estilo visual

Misma identidad que el pitch ([video-pitch.md → Estilo visual](video-pitch.md#estilo-visual-identidad-de-belo)): fondo grafito `#161618`, tarjetas `#232326`, acento verde menta `#2ef2b3`, violeta `#8466ff` solo para «aprobado por ti», ámbar `#ffc547` para alertas. Tipografía sans geométrica (Inter o Manrope). Movimiento sobrio, 200–300 ms, sin rebotes.

La app va **dentro de un marco de celular** centrado, con fondo grafito alrededor. Cuando se toca algo, un círculo suave marca el toque. Zoom suave al detalle importante (el precio con Belo, el código de aprobación, la razón del producto trampa).

## Material de la app

- **Demo publicada:** https://evolutronia-frontend.qaexqj.easypanel.host/ (se actualiza sola con `main`). Las pantallas de Finanzas, Historial y Ventas entran cuando se fusionen sus PR.
- **Capturas y grabaciones a 390×844 (celular):** las entrega la sesión del proyecto en la carpeta que indique el editor. Si falta un clip, se usa una tarjeta con la frase del guion, nunca una captura inventada.

## Guion (voz en off) y escenas

| # | Tiempo | Voz en off | En pantalla |
|---|---|---|---|
| 1 | 0:00–0:06 | «Vender en otro país ya es fácil. Cobrar, no.» | Tarjeta: **16 %** «de las ventas online de Latinoamérica cruza fronteras» |
| 2 | 0:06–0:18 | «Hoy se cobra contraentrega, despachando sin saber si te van a pagar, o con pasarelas que cobran más de 3 % por venta.» | Tarjeta: **12 %** «del ecommerce en Colombia se paga contraentrega» |
| 3 | 0:18–0:32 | «Con Evolutronia, tu tienda suma Pagar con Belo. El comprador paga por adelantado, más barato y sin crear cuenta.» | Celular: pantalla Ventas, la página `tutienda.com` con «Otro medio de pago» tachado frente a «Pagar con Belo». Toque en **Pagar con Belo** |
| 4 | 0:32–0:42 | «Sin pago confirmado no hay despacho. Y tu ganancia entra sola a tus alcancías.» | Celular: ganancia neta, «Enviar ganancia al reparto», luego Finanzas con la dona de alcancías |
| 5 | 0:42–0:55 | «Con su cupo, el agente compra lo que le pides. Compara, explica por qué, y si un producto intenta engañarlo, lo detecta.» | Celular: Pedir compra «cargador 65 W, máximo US$ 40», candidatos con su %, el producto trampa marcado al final |
| 6 | 0:55–1:05 | «Nada se compra sin tu aprobación: un código que vence en 15 minutos. Y el cupo baja.» | Celular: Bandeja, código, aprobar, el cupo baja |
| 7 | 1:05–1:12 | «Cada movimiento queda con su explicación.» | Celular: Historial |
| 8 | 1:12–1:15 | «Evolutronia. Belo pone la billetera; nosotros, el criterio.» | Cierre: **Evolutronia** · «El cobro de Belo en tu tienda» · `github.com/aimcfly/evolutronia` |

## Entrega

`evolutronia-explicativo.mp4` (H.264, AAC 48 kHz, voz a −14 LUFS, música a −28 LUFS) + `evolutronia-explicativo.srt`.
