"""Mapa del trabajo de una agencia SEO y qué parte hacen agentes de IA (AutoAd hoy / ideas).

Fuente de lo que AutoAd hace HOY: la guía de instalación de AutoAd SEO (nov. 2026) y los
correos del programa de partners. Todo lo demás es IDEA y no puede salir en un anuncio.
Uso: python3 agentes.py  (escribe AGENTES_SEO.md)
"""
from pathlib import Path

from finanzas import Supuestos, eur

# (tarea, cómo lo hace una agencia, cómo lo hace un agente, qué ganamos, estado)
MAPA = [
    ("Entender el negocio", "Reuniones de briefing y cuestionarios", "Alta guiada: analiza la web y propone el perfil (productos, público, tono, límites de lo que se puede afirmar) y una persona lo revisa", "Más rápido", "Hoy"),
    ("Palabras clave", "Un SEO con licencias de herramientas de pago", "Datos de búsqueda incluidos en AutoAd; propone temáticas y el cliente confirma las que encajan", "Más barato: sin licencias aparte", "Hoy"),
    ("Redacción", "Redactor, varias horas por artículo", "Escribe con el perfil, el tono y los límites de la marca", "Más barato y más rápido", "Hoy"),
    ("Revisión antes de publicar", "Un editor", "Modo revisión: el cliente aprueba cada borrador; o publicación automática si lo prefiere", "Más control", "Hoy"),
    ("Publicación", "Maquetar en el gestor de la web", "Publica directamente en la web (Shopify confirmado; resto de plataformas por confirmar)", "Más rápido", "Hoy"),
    ("Indexación", "A mano, cuando alguien se acuerda", "Conectores de Bing Webmaster Tools e IndexNow", "Más rápido", "Hoy"),
    ("Medición", "Un analista entrando en Search Console y GA4", "Search Console y GA4 conectados dentro de AutoAd, con datos reales", "Más rápido", "Hoy"),
    ("Velocidad de la web", "Auditoría puntual", "Conector de PageSpeed Insights", "Siempre a mano", "Hoy"),
    ("Fichas de producto (tiendas)", "Copywriter", "Optimización SEO de fichas en Shopify, solo con permiso expreso", "Más barato", "Hoy (opcional)"),
    ("Avisos", "Correos de la agencia", "Avisos por Telegram", "Más rápido", "Hoy"),
    ("Informe mensual", "Un PDF que el cliente no entiende", "Un agente lee Search Console y GA4 y explica en 5 líneas qué pasó y qué hará el mes siguiente", "Menos bajas", "Idea"),
    ("Refrescar artículos que caen", "Casi nunca se hace", "Detecta en Search Console artículos que pierden clics y los actualiza", "Mejores resultados", "Idea"),
    ("Enlazado interno", "A mano, si hay tiempo", "Enlaza cada artículo nuevo con los que ya existen sobre el mismo tema", "Mejor posicionamiento", "Idea"),
    ("Control de calidad", "Revisión puntual", "Un segundo agente revisa duplicados, artículos que compiten entre sí y afirmaciones prohibidas", "Protege del spam a escala", "Idea"),
    ("SEO local", "Gestión manual de la ficha de Google", "Publicaciones en Google Business Profile y borradores de respuesta a reseñas", "Clave para clínicas, reformas…", "Idea"),
    ("Buscadores con IA", "Aún pocas agencias lo trabajan", "Preguntas frecuentes, datos citables y marcado estructurado para salir en respuestas de IA", "Ángulo nuevo de venta", "Idea"),
    ("Auditoría de captación", "Gratis, a mano, en horas", "Con solo la URL: qué busca su cliente y 10 artículos que publicaríamos, en minutos", "Baja el CAC", "Idea"),
    ("Enlaces externos", "Prospección y correos a mano", "Busca webs afines y redacta correos que una persona aprueba", "Más rápido (con cuidado)", "Idea"),
    ("Elegir el blog en Shopify", "—", "Hoy publica en el primer blog de la tienda; falta un selector", "Necesario para escalar tiendas", "Mejora"),
    ("Panel para agencias", "—", "Varias webs de clientes en una cuenta, con marca de la agencia", "Escala el canal de partners", "Idea"),
]

# Ideas priorizadas por la palanca de negocio que mueven (ver FINANZAS.md)
PRIORIDADES = [
    ("Auditoría automática como gancho", "CAC", "Sustituye «déjanos tus datos» por «te mandamos qué busca tu cliente y 10 artículos para tu web». Más leads y mejor demo. Reutiliza lo que AutoAd ya hace."),
    ("Informe mensual en lenguaje claro", "Bajas", "Las bajas son lo que más mueve cuánto podemos pagar por cliente. Un cliente que ve en 5 líneas qué ha conseguido no se va."),
    ("Refrescar artículos que caen", "Bajas y resultados", "Más clics sin escribir más. Se apoya en Search Console, que ya está conectado."),
    ("Control de calidad con un segundo agente", "Riesgo", "Imprescindible antes de vender en volumen el plan de 100 artículos al día (ver riesgo abajo)."),
    ("Selector de blog en Shopify", "Riesgo", "Limitación conocida: hoy publica en el primer blog de la tienda."),
    ("SEO local (ficha de Google)", "Precio medio", "Encaja con los sectores de la campaña y justifica pasar del plan de 99 € al de 199 €."),
    ("Buscadores con IA", "Precio medio y mensaje", "Ángulo de anuncio nuevo y diferencial frente a agencias."),
    ("Panel para agencias", "Canal partners", "Hace que el programa de partners escale sin trabajo manual."),
]


def socio():
    """Cliente directo (Meta, CAC 300 €) frente a cliente traído por un partner (plan de 99 €)."""
    s = Supuestos()
    vida = s.vida_meses
    directo = s.ltv - 300
    margen_socio = s.cuota * 0.85 - s.coste_servicio
    partner = margen_socio * vida
    coste_equivalente = s.setup + s.cuota * 0.15 * vida
    return s, directo, margen_socio, partner, coste_equivalente


def tabla(cab, filas):
    return "\n".join(["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(f) + " |" for f in filas])


def escribir_md(path):
    s, directo, margen_socio, partner, equiv = socio()
    hoy = [m for m in MAPA if m[4].startswith("Hoy")]
    md = f"""# Agentes de IA frente al trabajo de una agencia SEO

Una agencia SEO es una cadena de tareas repetitivas hechas por personas que cobran por horas. Los agentes de IA hacen cada eslabón todos los días. Eso da tres ventajas, y cada una tiene una razón concreta:

- **Más barato:** no se pagan horas de personas, y los datos de palabras clave van incluidos, sin licencias de herramientas aparte.
- **Más rápido:** se publica cada día en vez de cada mes, y la indexación se avisa al publicar.
- **Mejor:** constancia, que es lo que más falla, y cada artículo sale de una búsqueda real y del perfil de la marca, con revisión opcional antes de publicar.

En los anuncios solo puede salir lo marcado como **Hoy**: está sacado de la guía de instalación de AutoAd y de los correos de partners. Lo marcado como **Idea** o **Mejora** es una propuesta de producto.

## 1. El mapa: tarea por tarea

{tabla(["Tarea", "Una agencia", "Con agentes", "Qué ganamos", "AutoAd"], [list(m) for m in MAPA])}

AutoAd ya cubre {len(hoy)} de las {len(MAPA)} tareas.

## 2. Qué construiría primero

Ordenado por la palanca de negocio que mueve:

{tabla(["Idea", "Mueve", "Por qué"], [list(p) for p in PRIORIDADES])}

## 3. Un riesgo a vigilar

Google considera spam el contenido generado a escala con el fin principal de manipular el posicionamiento, lo escriba una IA o una persona. Con 3 artículos al día y un perfil de marca bien hecho el riesgo es bajo. Con el plan de 100 artículos al día, sin un control de calidad, es real. Por eso en los anuncios hablamos de artículos útiles que responden a búsquedas reales, nunca de volumen a secas.

## 4. Dos formas de venderlo

### A. Al cliente final: «el equipo de una agencia, en agentes»

Es un cuerpo nuevo de guion (TF) con 5 hooks nuevos. Una agencia necesita alguien que investiga, alguien que escribe y alguien que publica, y cada hora la paga el cliente. AutoAd hace ese trabajo con agentes, incluidos los datos de búsqueda.

### B. A agencias y desarrolladores web: programa de partners

Es lo que ya ofrecéis por correo: la agencia se queda los {eur(s.setup)} de instalación de cada cliente y un 15 % de su cuota cada mes. Para ellos es SEO recurrente sin contratar a nadie. Hay un cuerpo nuevo de guion (PA) con 5 hooks para agencias.

Para nosotros, un cliente que trae un partner (plan de 99 €, mismos supuestos de `FINANZAS.md`) sale así:

{tabla(["", "Cliente directo por Meta (CAC 300 €)", "Cliente traído por un partner"], [
    ["Margen al mes", eur(s.margen_mes), eur(margen_socio) + " (cuota − 15 % − servicio)"],
    ["Valor neto en su vida media", eur(directo) + " (valor de vida − CAC)", eur(partner) + " (no cobramos la instalación)"],
    ["Caja que hay que adelantar", "El anuncio", "Nada"],
    ["Tiempo de venta nuestro", "Demo y seguimiento", "Lo vende el partner"],
])}

**Conclusión:** un cliente de partner vale casi lo mismo que uno de Meta a 300 € de CAC, sin adelantar caja ni hacer la venta. Equivale a pagar unos {eur(equiv)} por cliente, pero a plazos y solo mientras el cliente siga. Merece la pena empujar los dos canales a la vez.

**Ojo con el choque de mensajes:** los anuncios «no somos una agencia» y los de captar agencias no deben verlos las mismas personas. Van en campañas separadas, con el tono «las agencias no son malas, pero no pueden publicar cada día», y el hook de humor sobre el informe de la agencia (T21) no se usa en la campaña de partners.

## 5. Ideas de anuncio que salen de este mapa

- «Investigador, redactor y maquetador. Tres sueldos. O tres agentes de IA.»
- «Las agencias SEO venden horas. Nosotros, artículos publicados.»
- «Sin pagar herramientas SEO aparte: los datos de búsqueda van incluidos.» (Hoy)
- «Revisas cada artículo antes de que se publique. O lo dejas en automático.» (Hoy)
- «Tu Search Console, conectado: ves qué pasa con tu web sin pedir informes.» (Hoy)
- Cuando exista: «Pon tu web y en minutos te decimos qué busca tu cliente.» (Idea: auditoría automática)
- Cuando exista: «Un informe al mes, en cinco líneas que se entienden.» (Idea)
"""
    Path(path).write_text(md, encoding="utf-8")


if __name__ == "__main__":
    escribir_md(Path(__file__).parent / "AGENTES_SEO.md")
    s, d, m, p, eq = socio()
    print("directo", round(d), "partner", round(p), "margen socio", round(m, 2), "equivalente", round(eq))
