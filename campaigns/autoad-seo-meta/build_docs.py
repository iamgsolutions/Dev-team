"""Genera GUION.md (hoja de grabación) y CREATIVOS.md desde guion.json.

guion.json es la fuente única: la usa también el pipeline de edición.
Uso: python3 build_docs.py
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
WPS = 3.0  # palabras por segundo tras quitar silencios (jump cuts)


def secs(text: str) -> float:
    return len(text.split()) / WPS


def main() -> None:
    data = json.loads((HERE / "guion.json").read_text(encoding="utf-8"))
    lines = {l["id"]: l for l in data["lineas"]}

    titles = {
        "hook": "HOOKS (graba cada uno 2 veces: una seria y otra con más energía)",
        "problema": "PROBLEMA",
        "solucion": "SOLUCIÓN",
        "oferta": "OFERTA",
        "prueba": "PRUEBA",
        "cta": "LLAMADA A LA ACCIÓN",
    }
    out = ["# Hoja de grabación · AutoAd SEO", "",
           f"{len(lines)} frases. Mismo sitio, misma luz, misma ropa. Un clip por frase, en este orden.",
           "Las frases marcadas [CONFIRMAR] o [SOLO con datos reales] no se graban hasta confirmarlas.", ""]
    current = None
    for l in data["lineas"]:
        if l["bloque"] != current:
            current = l["bloque"]
            out += ["", f"## {titles[current]}", ""]
        out.append(f"**{l['id']}** · {l['texto']}  ")
        out.append(f"_Cómo decirlo:_ {l['nota']}  ")
        out.append(f"_Gráfico (lo pongo yo en edición):_ {l['grafico']}")
        out.append("")
    (HERE / "GUION.md").write_text("\n".join(out), encoding="utf-8")

    c = ["# Matriz de creativos · AutoAd SEO", "",
         "Cada creativo = 1 hook + 1 cuerpo. Duración estimada a ritmo de anuncio.", ""]
    for key, body in data["cuerpos"].items():
        c.append(f"- **Cuerpo {key} · {body['nombre']}:** {' → '.join(body['lineas'])}")
    c += ["", "| Creativo | Fase | Conjunto | Hook | Cuerpo | Duración aprox. |",
          "|---|---|---|---|---|---|"]
    for ad in data["creativos"]:
        ids = [ad["hook"]] + data["cuerpos"][ad["cuerpo"]]["lineas"]
        dur = sum(secs(lines[i]["texto"]) for i in ids)
        hook = lines[ad["hook"]]["texto"]
        c.append(f"| {ad['id']} | {ad['fase']} | {ad['conjunto']} | {ad['hook']}: {hook} | {ad['cuerpo']} | {dur:.0f} s |")
    (HERE / "CREATIVOS.md").write_text("\n".join(c) + "\n", encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
