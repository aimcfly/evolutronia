# Belo: lo que sabemos de la plataforma

Conocimiento para el equipo y sus agentes. Cada dato dice de dónde salió; lo no confirmado está marcado.

## Qué es

Belo es una billetera para Latinoamérica: recibir pagos del exterior, tener saldos en varias monedas (pesos, reales, dólares, dólares digitales), convertir entre ellas, pagar con tarjeta o QR y enviar plata a otros países. Está construyendo «banca agéntica»: que esos mismos productos los pueda operar un agente de IA.

Ojo: **Belo no es Belvo.** Belvo es otra empresa (open finance, México). Al buscar documentación se mezclan.

## Problemas que resuelve (el ángulo del pitch)

- Fricción y costo al recibir pagos del exterior.
- Dificultad para mover saldos desde otras plataformas.
- Pérdida de valor por devaluación de la moneda local.
- Transferencias internacionales lentas y complejas.
- Herramientas financieras dispersas.

## El MCP de Belo

Fuente: guía oficial de la hackatón «belo para agentes · cómo conectar el MCP».

| Dato | Valor |
|---|---|
| URL | `https://b2b.belo.app/mcp` |
| Autenticación | OAuth. El agente se registra solo: no hace falta client ID ni secreto |
| Consultar | saldos, movimientos y **alcancías** |
| Operar | transferir, convertir monedas, retirar por pix |
| Aprobación | **cada operación que mueve plata la aprueba la persona en Belo, con un código que le llega por correo** |

Requisitos: cuenta de Belo con identidad verificada y estar inscrito en la hackatón (Belo da de alta el correo). Se entra con el correo de la cuenta de Belo.

Conectar en Claude Code:

```bash
claude mcp add --transport http belo https://b2b.belo.app/mcp
# luego, dentro de Claude Code: /mcp → belo → autenticar
```

En claude.ai / Claude Desktop: Configuración → Conectores → Agregar conector personalizado → nombre `belo`, URL la del MCP.

**Sin confirmar** (prensa y repos de otros equipos, no documentación oficial): que la primera versión ofrece ocho servicios, incluidos rendimientos, compra de cripto y manejo de tarjetas; y que la aprobación vence a los 15 minutos. Nosotros usamos 15 minutos en el simulado; si el dato real es otro, es una constante.

## Cómo se mapea nuestro producto a Belo

| Nuestro concepto | En Belo |
|---|---|
| Saldo principal | saldo de la cuenta |
| Alcancías del reparto (alquiler, impuestos, emergencia) | alcancías |
| Cupo del agente | una alcancía dedicada al agente |
| Reparto de un ingreso | transferencias del saldo a las alcancías |
| Detectar que entró un ingreso | consulta de movimientos |
| Aprobación con código | el flujo de aprobación propio de Belo |
| Ingreso en otra moneda (extra) | convertir monedas |

Por eso el adaptador `BeloGateway` tiene exactamente esas operaciones. En el MVP las cumple un simulado; el adaptador MCP real es un extra y no cambia el núcleo.

## Reglas para trabajar con el MCP real

- La cuenta de Belo de cada quien tiene **plata real**. Para desarrollar y para la demo se usa el simulado.
- Si alguien prueba el MCP real, solo consultas (saldos, movimientos, alcancías). Ninguna operación.
- Nunca se suben al repo tokens, respuestas reales del MCP ni datos de una cuenta.
