# AutoAd SEO · Vídeos con persona real + campaña Meta (300 €)

| Archivo | Para qué |
|---|---|
| `FINANZAS.md` | Cuánto podemos pagar por cliente, cuánto invertir al día y la regla de reinversión, con simulación a 12 meses |
| `GUION.md` | Hoja de grabación en dos sesiones: frases, cómo decirlas y qué gráfico va encima |
| `CREATIVOS.md` | 31 creativos de lanzamiento y 3 de partners, el guion completo de cada uno y los hooks de reserva |
| `AGENTES_SEO.md` | Qué parte del trabajo de una agencia SEO hacen agentes de IA (hoy y en ideas), qué construir primero y el canal de partners |
| `CAMPANA.md` | Validación de 300 € en Meta: estructura, reglas, formulario, textos y seguimiento |
| `guion.json` | Fuente única de frases, cuerpos y creativos. De aquí salen los documentos y el montaje de los vídeos |
| `finanzas.py` | Modelo económico; regenera `FINANZAS.md` (`python3 finanzas.py`) |
| `agentes.py` | Mapa de tareas y cuentas de partners; regenera `AGENTES_SEO.md` (`python3 agentes.py`) |
| `build_docs.py`, `build_page.py`, `page_tpl.html` | Regeneran `GUION.md`, `CREATIVOS.md` y la página (`page.html`) |

## Cómo está montado el guion

- **161 frases cortas** (2-4 s) y **19 hooks visuales** (acciones de 1-2 s sin hablar), en dos sesiones. La **sesión 1 (124 tomas)** basta para lanzar.
- **68 hooks hablados de 33 tipos:** 39 de frío (5 de ellos por sector), 14 de consideración, 10 de decisión y 5 para agencias (partners).
- **19 cuerpos** de 11-31 s: web parada, no somos una agencia, el equipo de una agencia en agentes, precio, imagina tu web en 3 meses, uno por sector (clínicas, despachos, reformas, inmobiliarias y tiendas online), cómo funciona, agencia vs AutoAd, objeciones, expectativas honestas, por qué existe AutoAd, oferta clara, última llamada y qué pasa en la demo; y el programa de partners, para una campaña aparte.
- **Cada hook dice con qué cuerpos enlaza bien:** 80 combinaciones que se leen de corrido, y cada una puede abrir con cualquier hook visual.
- **Frases de relanzamiento a mitad de vídeo** («Así que hicimos esto», «Y aquí viene lo bueno», «Y te voy a ser honesto») para mantener la atención.

## Cómo grabar (sesión 1: unos 80 min · sesión 2: unos 40 min)

1. **Móvil en vertical (9:16)**, 4K o 1080p a 30 fps, a la altura de los ojos. Deja aire por encima de la cabeza: luego recorto también a 4:5 para el feed.
2. **Micro de solapa** si tienes. Si no, habitación pequeña con muebles (sin eco) y el móvil a 1 m.
3. **Luz de ventana de frente o en diagonal**, nunca detrás de ti.
4. **Mismo sitio, misma ropa, misma luz** en todas las frases (si no, los cortes cantan).
5. **Un clip por frase**, en el orden de la hoja. Antes de hablar, 1 segundo quieto mirando a cámara; al terminar, otro segundo quieto.
6. Si te equivocas, repite la frase en el mismo clip. Me quedo con la última toma buena.
7. **Los hooks, dos veces cada uno**: una seria y otra con más energía. 
8. Las frases marcadas **[CONFIRMAR]** (OFE08, OBJ07, PA03, PA04, PA06), **[ADAPTA]** (FUN01-FUN03) o **[SOLO con datos reales]** (PRU02) no las grabes hasta resolverlas.

**Atrezo para los hooks visuales:** hoja impresa con una web, papelera, móvil, portátil, folio que ponga «FACTURA AGENCIA», moneda de 1 €, pósits y rotulador gordo (tres escritos: Investiga, Escribe, Publica), americana o corbata, calendario o libreta, 5 folios y un paquete de folios, taza de café y bolígrafo.

Nombres de archivo: da igual, pero que estén en el orden de grabación. Súbelos a una carpeta de Google Drive y pásame el enlace.

## Además de los clips, necesito

- **Grabaciones de pantalla reales de AutoAd**: el panel, la lista de palabras clave, un artículo escribiéndose y un artículo publicado en una web (30-60 s cada una). Son los gráficos que más venden, y mejor reales que de mentira.
- **Datos de un cliente real** (Search Console o Analytics) con su permiso, si los tenemos. Si no, no hay frase PRU02.
- Logo de AutoAd (PNG/SVG) y colores de marca.
- Confirmar: ¿hay permanencia? ¿Con qué plataformas web funciona? ¿Qué se configura en la puesta en marcha?

## Qué hago yo con los clips

1. Detecto y corto silencios y tomas falladas (jump cuts).
2. Monto cada creativo según `guion.json` (hook + cuerpo).
3. Subtítulos animados palabra a palabra, con palabras clave en color.
4. Gráficos y animaciones del campo «gráfico» de cada frase, zooms de énfasis, sonidos (whoosh, pop) y música de fondo baja.
5. Exporto 9:16 (Reels y Stories) y 4:5 (feed) de cada creativo.
6. Te los paso para revisar antes de subirlos a Meta.
