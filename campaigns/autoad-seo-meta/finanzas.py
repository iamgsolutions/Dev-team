"""Modelo económico de la captación de AutoAd SEO con Meta Ads.

Todos los importes sin IVA. Los supuestos marcados como SUPUESTO hay que
sustituirlos por datos reales en cuanto los tengamos.
Uso: python3 finanzas.py  (escribe FINANZAS.md e imprime un resumen)
"""
from dataclasses import dataclass, replace
from pathlib import Path


@dataclass
class Supuestos:
    setup: float = 199.0          # puesta en marcha, pago único (dato real)
    cuota: float = 99.0           # plan básico al mes (dato real); planificamos con el más barato
    coste_servicio: float = 10.0  # SUPUESTO: APIs de IA + infraestructura por cliente y mes
    churn: float = 0.08           # SUPUESTO: 8 % de bajas al mes (vida media 12,5 meses)
    conv_lead_cliente: float = 0.06  # SUPUESTO: 6 % de leads acaban en cliente
    elasticidad: float = 0.2      # SUPUESTO: cada vez que se dobla el gasto por encima de 30 €/día, el CAC sube un 15 %

    @property
    def margen_mes(self) -> float:
        return self.cuota - self.coste_servicio

    @property
    def caja_al_firmar(self) -> float:
        """Lo que entra el día que firma: puesta en marcha + primera cuota, menos el servicio del mes."""
        return self.setup + self.cuota - self.coste_servicio

    @property
    def vida_meses(self) -> float:
        return 1 / self.churn

    @property
    def ltv(self) -> float:
        """Margen total esperado de un cliente durante toda su vida."""
        return self.setup + self.margen_mes * self.vida_meses

    def payback_meses(self, cac: float) -> float:
        """Meses de cuota hasta recuperar el CAC (0 si se recupera al firmar)."""
        falta = cac - self.caja_al_firmar
        return 0.0 if falta <= 0 else 1 + falta / self.margen_mes

    def cac_real(self, cac: float, gasto_dia: float) -> float:
        """El CAC empeora al escalar: rendimientos decrecientes por encima de 30 €/día."""
        return cac * max(1.0, gasto_dia / 30) ** self.elasticidad

    def cac_maximos(self) -> dict:
        return {
            "autofinanciado": self.caja_al_firmar,                 # se paga al firmar
            "payback_3_meses": self.setup + 3 * self.margen_mes,   # se paga en 3 meses
            "ltv_3x": self.ltv / 3,                                # LTV/CAC = 3
        }


@dataclass
class Regla:
    """Regla de reinversión diaria: base + por cliente nuevo (30 días) + por cliente activo."""
    base_dia: float = 15.0
    por_cliente_nuevo_dia: float = 10.0   # ≈ 300 € al mes: reinvierte la caja de la firma
    por_cliente_activo_dia: float = 1.0   # ≈ 30 €/mes: un tercio del margen mensual
    tope_clientes_mes: float = 10.0       # SUPUESTO: capacidad de demos y puestas en marcha
    cac_techo: float = 400.0              # no se gasta por encima del nivel en que el CAC real pasa de aquí


def simular(s: Supuestos, cac: float, regla: Regla, meses: int = 12, gasto_mes1: float = 300.0):
    """Simulación mensual con valores esperados (clientes fraccionarios)."""
    filas, activos, caja, gasto = [], 0.0, 0.0, gasto_mes1
    caja_min = 0.0
    for m in range(1, meses + 1):
        # tope por capacidad: no gastar más de lo que cuesta llenar las plazas del mes
        while gasto > 0 and (gasto / s.cac_real(cac, gasto / 30) > regla.tope_clientes_mes
                             or s.cac_real(cac, gasto / 30) > max(regla.cac_techo, cac)):
            gasto *= 0.98
        cac_m = s.cac_real(cac, gasto / 30)
        nuevos = gasto / cac_m
        activos = activos * (1 - s.churn) + nuevos
        ingresos = nuevos * s.setup + activos * s.cuota
        neto = ingresos - activos * s.coste_servicio - gasto
        caja += neto
        caja_min = min(caja_min, caja)
        filas.append({"mes": m, "gasto": gasto, "gasto_dia": gasto / 30, "cac": cac_m, "nuevos": nuevos, "activos": activos,
                      "mrr": activos * s.cuota, "neto": neto, "caja": caja})
        gasto = 30 * (regla.base_dia + regla.por_cliente_nuevo_dia * nuevos + regla.por_cliente_activo_dia * activos)
    return filas, caja_min


ESTRATEGIAS = {
    "Prudente": Regla(base_dia=10, por_cliente_nuevo_dia=10, por_cliente_activo_dia=0),
    "Equilibrada": Regla(base_dia=15, por_cliente_nuevo_dia=10, por_cliente_activo_dia=1),
    "Agresiva": Regla(base_dia=30, por_cliente_nuevo_dia=10, por_cliente_activo_dia=2),
}


def presupuesto_dia(clientes_mes: float, cac: float) -> float:
    return clientes_mes * cac / 30


def eur(x: float) -> str:
    x = 0.0 if abs(x) < 0.5 else x
    return f"{x:,.0f} €".replace(",", ".")


def tabla(cab, filas):
    return "\n".join(["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(map(str, f)) + " |" for f in filas])


def escribir_md(path):
    s = Supuestos()
    mx = s.cac_maximos()
    sim = {(n, c): simular(s, c, r) for n, r in ESTRATEGIAS.items() for c in (200, 300, 400)}
    eq300, _ = sim[("Equilibrada", 300)]
    md = [f"""# Cuánto invertir en Meta para AutoAd SEO

Todos los importes sin IVA. Lo marcado como **supuesto** se sustituye por datos reales en cuanto los tengamos (en 4-6 semanas).

## La respuesta corta

- **CAC objetivo: 300 €. Techo: 400 €.** Hasta unos {eur(mx['autofinanciado'])}, cada cliente paga su propio anuncio el mismo día que firma.
- **Presupuesto diario = clientes que quieres al mes × CAC ÷ 30.** Con 5 clientes al mes y un CAC de 300 € salen **{presupuesto_dia(5, 300):.0f} €/día**.
- **Regla de reinversión (la que aplico yo cada día):**
  **presupuesto diario = 15 € + 10 € por cada cliente nuevo de los últimos 30 días + 1 € por cada cliente activo.**
  Cada cliente que entra sube 10 €/día el gasto durante un mes (es justo lo que pagó al firmar) y deja 1 €/día para siempre (un tercio de su margen).
- **Primero se valida:** 300 € en 14 días. Nada de escalar hasta tener 3 clientes y saber el CAC real.

## 1. Lo que vale un cliente

{tabla(["Concepto", "Importe", "De dónde sale"], [
    ["Puesta en marcha", eur(s.setup), "Dato real, pago único"],
    ["Cuota plan básico", eur(s.cuota) + "/mes", "Dato real; planifico con el plan más barato"],
    ["Coste de servicio", eur(s.coste_servicio) + "/mes", "**Supuesto**: APIs de IA e infraestructura"],
    ["Margen mensual", eur(s.margen_mes) + "/mes", "Cuota − servicio"],
    ["Caja el día que firma", eur(s.caja_al_firmar), "Puesta en marcha + 1.ª cuota − servicio"],
    ["Bajas al mes", f"{s.churn:.0%}", f"**Supuesto** (vida media {s.vida_meses:.1f} meses)"],
    ["Valor de vida (margen)", eur(s.ltv), "Puesta en marcha + margen × vida media"],
])}

Cada cliente en el plan de 199 € o de 499 € es margen extra que no estoy contando.

## 2. Cuánto podemos pagar por cliente (CAC)

{tabla(["Criterio", "CAC máximo", "Qué significa"], [
    ["Autofinanciado", eur(mx["autofinanciado"]), "El cliente paga su anuncio el día que firma. Crecer no consume caja"],
    ["Recuperado en 3 meses", eur(mx["payback_3_meses"]), "Adelantamos caja, pero vuelve en 3 cuotas"],
    ["Valor de vida = 3 × CAC", eur(mx["ltv_3x"]), "Regla clásica de negocio sano"],
])}

**Por eso: objetivo 300 € y techo 400 €.** A 300 € el cliente se recupera en {s.payback_meses(300):.1f} meses; a 400 €, en {s.payback_meses(400):.1f}.

Lo que más mueve estos números son las bajas. Si en vez del 8 % se va el 15 % al mes, el valor de vida baja a {eur(replace(s, churn=.15).ltv)} y el techo sano baja a {eur(replace(s, churn=.15).ltv / 3)}.

{tabla(["Bajas al mes", "Vida media", "Valor de vida", "CAC sano (valor ÷ 3)"],
      [[f"{c:.0%}", f"{1 / c:.0f} meses", eur(replace(s, churn=c).ltv), eur(replace(s, churn=c).ltv / 3)] for c in (0.05, 0.08, 0.12, 0.15)])}

## 3. Coste por lead máximo

El CAC sale del coste por lead y de qué parte de los leads acaba firmando. Esto es lo máximo que podemos pagar por lead para no pasar el CAC:

{tabla(["Leads que acaban en cliente", "CAC 250 €", "CAC 300 €", "CAC 400 €"],
      [[f"{v:.0%}"] + [eur(c * v) for c in (250, 300, 400)] for v in (0.03, 0.05, 0.06, 0.08, 0.10)])}

Con un formulario bien cualificado y llamada en menos de 5 minutos, lo normal en B2B es que firme entre el 3 % y el 10 % de los leads (**supuesto**, lo medimos en la validación).

## 4. Presupuesto diario según el objetivo

{tabla(["Clientes nuevos al mes", "CAC 200 €", "CAC 300 €", "CAC 400 €", "Demos al mes (aprox.)"],
      [[n] + [f"{presupuesto_dia(n, c):.0f} €/día" for c in (200, 300, 400)] + [f"{n * 3}-{n * 4}"] for n in (3, 5, 8, 10, 15)])}

La última columna importa: cada cliente necesita 3-4 demos, y cada uno su puesta en marcha. A partir de 10 clientes al mes la capacidad, no el dinero, pasa a ser el límite.

## 5. La regla de reinversión, en la práctica

- **Hoy, sin clientes:** 15 €/día.
- **Entra un cliente el martes:** desde el miércoles, 25 €/día durante 30 días.
- **Entran tres en una semana:** 15 + 30 + 3 = 48 €/día.
- **Con 20 clientes activos y 5 nuevos este mes:** 15 + 50 + 20 = 85 €/día.

Si el CAC real pasa de 400 €, se congela la regla, se vuelve a 15 €/día y se arregla lo que falle (creativos, formulario o demo) antes de seguir.

## 6. Fases y cuándo pasar a la siguiente

{tabla(["Fase", "Gasto", "Pasa a la siguiente si…", "Se para si…"], [
    ["0 · Validación", "300 € en 14 días (~21 €/día)", "≥ 1 cliente o ≥ 5 demos con buena pinta", "< 3 demos tras 300 € → fallan anuncios u oferta"],
    ["1 · Confirmación", "Regla con base 15 €/día", "≥ 3 clientes con CAC ≤ 400 €", "CAC > 450 € tras 600 € más"],
    ["2 · Crecimiento", "Regla con base 15-30 €/día", "≥ 10 clientes con CAC ≤ 300 € y bajas < 10 %", "CAC 30 días > 400 €"],
    ["3 · Escala", "Regla sin base fija, tope por capacidad", "—", "Demos sin hueco en agenda o CAC > 350 €"],
])}

Si con 300 € hay demos pero no clientes, el problema no está en Meta sino en la demo o en el precio: no se sube presupuesto hasta arreglarlo.

## 7. Simulación a 12 meses

Tres formas de aplicar la regla. Incluye que el CAC empeora al subir el gasto (+15 % cada vez que se dobla por encima de 30 €/día, **supuesto**), un tope de 10 clientes nuevos al mes por capacidad (**supuesto**) y que nunca se gasta por encima del nivel en que el CAC real pasa de 400 €.

- **Prudente:** 10 €/día + 10 € por cliente nuevo. No reinvierte cuotas.
- **Equilibrada:** 15 €/día + 10 € por cliente nuevo + 1 € por cliente activo. **La que recomiendo.**
- **Agresiva:** 30 €/día + 10 € por cliente nuevo + 2 € por cliente activo.

{tabla(["CAC", "Estrategia", "Clientes activos mes 12", "Cuota mensual mes 12", "Gasto diario mes 12", "Gasto total Meta", "Caja acumulada", "Lo máximo que hay que adelantar"],
      [[eur(c), n, f"{sim[(n, c)][0][-1]['activos']:.0f}", eur(sim[(n, c)][0][-1]["mrr"]), f"{sim[(n, c)][0][-1]['gasto_dia']:.0f} €",
        eur(sum(x["gasto"] for x in sim[(n, c)][0])), eur(sim[(n, c)][0][-1]["caja"]), eur(-sim[(n, c)][1])]
       for c in (200, 300, 400) for n in ESTRATEGIAS])}

Lo que dice la tabla:
- **Con CAC de 200 €** las tres estrategias acaban igual: el límite es la capacidad de atender clientes, no el dinero.
- **Con CAC de 300 €** la equilibrada casi no pide adelantar caja y acaba el año con unos {eur(sim[("Equilibrada", 300)][0][-1]["mrr"])} al mes de cuotas.
- **Con CAC de 400 €** da igual la estrategia: por encima de unos 30 €/día el CAC real se pasa del techo, así que el negocio se queda en unos {sim[("Equilibrada", 400)][0][-1]["activos"]:.0f} clientes. A ese CAC no se acelera: se trabaja en bajarlo (creativos, formulario, demo).
- **Pasar de 300 € a 400 € de CAC** significa acabar el año con unos {sim[("Equilibrada", 400)][0][-1]["activos"]:.0f} clientes en vez de {sim[("Equilibrada", 300)][0][-1]["activos"]:.0f}. Cada euro de CAC cuenta.

Equilibrada con CAC de 300 €, mes a mes:

{tabla(["Mes", "Gasto diario", "CAC real", "Clientes nuevos", "Activos", "Cuota mensual", "Caja acumulada"],
      [[f["mes"], "300 € en 14 días" if f["mes"] == 1 else f"{f['gasto_dia']:.0f} €", eur(f["cac"]), f"{f['nuevos']:.1f}", f"{f['activos']:.1f}", eur(f["mrr"]), eur(f["caja"])] for f in eq300])}

La caja no incluye sueldos ni vuestro tiempo en demos y puestas en marcha.

## 8. Lo que hay que medir para cambiar los supuestos

1. **CAC real:** gasto de 30 días ÷ clientes de 30 días (fiable a partir de 3 clientes).
2. **Leads que firman:** clientes ÷ leads, por creativo.
3. **Bajas al mes:** el dato que más mueve cuánto podemos pagar.
4. **Coste de servicio por cliente:** factura de APIs ÷ clientes activos.
5. **Mezcla de planes:** cada cliente de 199 € o 499 € sube lo que podemos pagar.

Revisa que la cuenta publicitaria de Meta tenga el NIF-IVA de la empresa: sin él, Meta puede añadir IVA al gasto y todo esto sale un 21 % más caro.
"""]
    Path(path).write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    escribir_md(Path(__file__).parent / "FINANZAS.md")
    s = Supuestos()
    print("margen/mes", s.margen_mes, "caja al firmar", s.caja_al_firmar, "LTV", round(s.ltv), s.cac_maximos())
    for cac in (200, 300, 400):
        print("CAC", cac, "payback", round(s.payback_meses(cac), 1))
        for n, r in ESTRATEGIAS.items():
            f, mn = simular(s, cac, r)
            u = f[-1]
            print(f"  {n:11} m12 activos {u['activos']:5.1f} MRR {eur(u['mrr']):>8} gasto/día m12 {u['gasto_dia']:5.1f} "
                  f"gasto total {eur(sum(x['gasto'] for x in f)):>8} caja {eur(u['caja']):>9} caja mín {eur(mn)}")
