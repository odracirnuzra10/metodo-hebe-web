#!/usr/bin/env python3
"""Políticas Comerciales: genera la página y la enlaza en todo el sitio.

Hace cuatro cosas, todas idempotentes (se puede correr las veces que haga falta):
1. Genera /politicas-comerciales a partir del texto literal en
   docs/politicas-comerciales.md, con la fecha de vigencia arriba (VIGENCIA).
2. Agrega el enlace «Políticas Comerciales» al menú principal (escritorio y móvil)
   y al pie de página de cada HTML.
3. Pone el aviso de retracto junto a cada precio de plan o tratamiento (PRECIOS).
4. Inserta la hoja de estilos del aviso en cada página que lo lleva.

Uso: python3 scripts/politicas_comerciales.py
"""
from __future__ import annotations

import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

# ── Fecha de vigencia: cambiar aquí y volver a correr el script ──────────────
VIGENCIA = "01-04-2026"
VIGENCIA_ISO = "2026-04-01"

SLUG = "politicas-comerciales"
AVISO = (
    '<span class="aviso-politicas" data-politicas role="note">'
    "<strong>Este servicio no admite derecho a retracto ni devolución de dinero.</strong> "
    "Plazo para iniciar: hasta 4 meses desde la compra. "
    "Plazo para terminar: 4 meses desde el inicio del plan. "
    f'<a href="/{SLUG}">Ver Políticas Comerciales</a></span>'
)
# Dentro de una tarjeta que ya es un enlace no se puede anidar otro <a>.
AVISO_SIN_ENLACE = AVISO.replace(
    f'<a href="/{SLUG}">Ver Políticas Comerciales</a>',
    f'<span class="aviso-politicas-link" role="link" tabindex="0" '
    f'onclick="event.preventDefault();event.stopPropagation();location.href=\'/{SLUG}\'" '
    f'onkeydown="if(event.key===\'Enter\'){{event.preventDefault();event.stopPropagation();location.href=\'/{SLUG}\'}}">'
    f'Ver Políticas Comerciales</span>')
CSS = """<style id="politicas-css">
.aviso-politicas{display:block;margin:12px 0;padding:10px 14px;background:#FFF4DC;border:1px solid #E8B44C;border-left:5px solid #C98A00;border-radius:8px;color:#3B2A00;font-family:'Inter','Sora',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;font-size:14px;font-weight:500;font-style:normal;line-height:1.5;letter-spacing:normal;text-transform:none;text-align:left;white-space:normal}
.aviso-politicas strong{font-weight:700;color:#3B2A00}
.aviso-politicas-link{color:#7A4E00;font-weight:700;text-decoration:underline;text-underline-offset:3px;cursor:pointer}
.aviso-politicas a{color:#7A4E00;font-weight:700;text-decoration:underline;text-underline-offset:3px}
</style>"""

# Páginas con UN solo aviso, puesto a mano en «Antes de contratar» (pedido de Ricardo, 2026-12-30).
UN_AVISO = {"planes/index.html", "planes.html"}

ROOT = Path(__file__).resolve().parent.parent
BRANDS = {
    "hebe": {
        "site": ROOT / "public",
        "base": "https://www.metodohebe.cl",
        "nombre": "Método Hebe",
        "template": "politica-de-privacidad.html",
        "out": "politicas-comerciales.html",
        "precios": ["1.977.990", "1.799.990", "2.677.990"],
        "excluir": {"franquicia/index.html"},
    },
    "lumina": {
        "site": ROOT,
        "base": "https://www.protocololumina.cl",
        "nombre": "Protocolo Lumina",
        "template": "clinica/como-confirmamos-tu-hora-por-whatsapp/index.html",
        "out": "politicas-comerciales/index.html",
        "precios": ["1.177.990", "1.477.990", "1.977.990", "1.997.990", "2.477.990",
                    "2.677.990", "3.677.990", "4.177.990"],
        "excluir": {"franquicia/index.html"},
    },
}

BRAND = "hebe" if (ROOT / "public" / "evaluacion.html").exists() else "lumina"
CFG = BRANDS[BRAND]
SITE: Path = CFG["site"]
PRICE_RE = re.compile("|".join(re.escape(p) for p in CFG["precios"]))
AVISO_RE = re.compile(r'<span class="aviso-politicas" data-politicas role="note">.*?Ver Políticas Comerciales</(?:a|span)></span>', re.S)
CSS_RE = re.compile(r'<style id="politicas-css">.*?</style>\n?', re.S)


# ── 1. Página ────────────────────────────────────────────────────────────────
def cuerpo_politicas() -> tuple[str, str]:
    """Convierte el texto literal en HTML. No cambia ni una palabra."""
    lineas = [l.rstrip() for l in (ROOT / "docs" / "politicas-comerciales.md").read_text(encoding="utf-8").splitlines()]
    lineas = [l for l in lineas if l.strip()]
    titulo = lineas[0]
    out, lista = [], False
    for l in lineas[1:]:
        e = html.escape(l, quote=False)
        if l.startswith("• "):
            if not lista:
                out.append("<ul>")
                lista = True
            item = html.escape(l[2:], quote=False)
            item = re.sub(r"^([^:]{2,60}):", r"<strong>\1:</strong>", item, count=1)
            out.append(f"  <li>{item}</li>")
            continue
        if lista:
            out.append("</ul>")
            lista = False
        m = re.match(r"^(\d+)\. (.+)$", l)
        if m:
            out.append(f'<h2 id="p{m.group(1)}">{e}</h2>')
        else:
            e = re.sub(r"^([^:.]{2,45}):", r"<strong>\1:</strong>", e, count=1)
            out.append(f"<p>{e}</p>")
    if lista:
        out.append("</ul>")
    return titulo, "\n".join(out)


def generar_pagina() -> None:
    tpl = (SITE / CFG["template"]).read_text(encoding="utf-8")
    titulo, cuerpo = cuerpo_politicas()
    url = f"{CFG['base']}/{SLUG}"
    desc = (f"Políticas Comerciales de {CFG['nombre']}: evaluación previa, derecho a retracto, "
            "plazos para iniciar y terminar el plan, congelación, reprogramación y reclamos.")
    page_title = f"Políticas Comerciales — {CFG['nombre']}"
    vig = (f'<p class="politicas-vigencia"><strong>Vigentes desde el '
           f'<time datetime="{VIGENCIA_ISO}">{VIGENCIA}</time></strong></p>')
    main = f"""<h1>{html.escape(titulo, quote=False)}</h1>
    {vig}
{cuerpo}"""

    head_end = tpl.index("</head>")
    head = tpl[:head_end]
    head = re.sub(r"<title>.*?</title>", f"<title>{page_title}</title>", head, flags=re.S)
    head = re.sub(r'(<meta name="description" content=")[^"]*', rf"\g<1>{desc}", head)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*', rf"\g<1>{desc}", head)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*', rf"\g<1>{page_title}", head)
    head = re.sub(r'(<meta property="og:type" content=")[^"]*', r"\g<1>website", head)
    head = re.sub(r'(<link rel="canonical" href=")[^"]*', rf"\g<1>{url}", head)
    head = re.sub(r'(<link rel="alternate" hreflang="[^"]+" href=")[^"]*', rf"\g<1>{url}", head)
    head = re.sub(r'(<meta property="og:url" content=")[^"]*', rf"\g<1>{url}", head)
    # Sin JSON-LD heredado de la plantilla: era de otra página.
    head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>\s*', "", head, flags=re.S)
    head = re.sub(r"<!-- /?PUENTE-AEO-GRAPH -->\s*", "", head)
    head = head.rstrip() + """
<style>
.politicas-doc h1{font-size:clamp(26px,4vw,40px);line-height:1.15;margin:0 0 12px}
.politicas-vigencia{display:inline-block;margin:0 0 22px;padding:8px 14px;border-radius:8px;background:#FFF4DC;border:1px solid #E8B44C;color:#3B2A00;font-size:15px}
.politicas-doc h2{font-size:clamp(19px,2.6vw,24px);margin:32px 0 10px;scroll-margin-top:90px}
.politicas-doc p,.politicas-doc li{font-size:16px;line-height:1.7;margin:0 0 12px}
.politicas-doc ul{padding-left:22px;margin:0 0 16px}
</style>
"""
    if BRAND == "hebe":
        start = tpl.index('<div class="breadcrumb">')
        end = tpl.index("</article>") + len("</article>")
        body = f"""<div class="breadcrumb"><div class="wrap"><a href="{CFG['base']}/">Inicio</a><span>›</span><strong>Políticas Comerciales</strong></div></div>
<article class="article-body politicas-doc" style="padding-top:clamp(28px,4vw,56px)"><div class="wrap">
    {main}
  </div>
</article>"""
    else:
        start = tpl.index('<main class="narrow article">')
        end = tpl.index("</section>", tpl.index('<section class="clinica-faq"')) + len("</section>")
        body = f"""<main class="narrow article politicas-doc">
  <p class="crumbs"><a href="/">Inicio</a> / Políticas Comerciales</p>
  {main}
</main>"""
    pagina = head + tpl[head_end:start] + body + tpl[end:]
    out = SITE / CFG["out"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(pagina, encoding="utf-8")


# ── 2. Menú y pie ────────────────────────────────────────────────────────────
LINK_MARK = f'href="/{SLUG}"'


def enlazar(t: str) -> str:
    # Menú de escritorio, variante <ul class="nav-links"> (Lumina)
    def ul(m: re.Match) -> str:
        bloque = m.group(0)
        if LINK_MARK in bloque:
            return bloque
        return bloque[: -len("</ul>")] + f'<li><a href="/{SLUG}">Políticas Comerciales</a></li></ul>'
    t = re.sub(r'<ul class="nav-links">.*?</ul>', ul, t, count=1, flags=re.S)

    # Menú de escritorio y móvil, variante <div class="nav-links"> (Hebe)
    def div(m: re.Match) -> str:
        bloque = m.group(0)
        if LINK_MARK in bloque:
            return bloque
        return bloque[: -len("</div>")] + f'  <a href="/{SLUG}">Políticas Comerciales</a>\n    </div>'
    t = re.sub(r'<div class="nav-links" role="navigation">.*?</div>', div, t, count=1, flags=re.S)

    # Menús móviles de Lumina
    t = re.sub(r'<div class="mob" id="mobileMenu">.*?<a class="nav-cta"', lambda m: mob_simple(m.group(0)), t, count=1, flags=re.S)
    t = re.sub(r'<div class="mob-menu-inner">.*?<a class="mob-menu-cta"', lambda m: mob_inner(m.group(0)), t, count=1, flags=re.S)

    # Pie de página
    for clase in ("footer-bottom", "foot-bottom"):
        m = re.search(rf'<div class="{clase}">', t)
        if m:
            fin = t.index("</div>", m.end())
            if LINK_MARK not in t[m.end():fin]:
                t = t[: m.end()] + f'\n    <span><a href="/{SLUG}">Políticas Comerciales</a></span>' + t[m.end():]
            break
    else:
        if "</footer>" in t and LINK_MARK not in t[t.rfind("<footer"):]:
            t = t.replace("</footer>", f'<p class="foot-politicas"><a href="/{SLUG}">Políticas Comerciales</a></p>\n</footer>', 1)
    return t


def mob_simple(bloque: str) -> str:
    if LINK_MARK in bloque:
        return bloque
    return bloque[: -len('<a class="nav-cta"')] + f'<a href="/{SLUG}">Políticas Comerciales</a>\n  <a class="nav-cta"'


def mob_inner(bloque: str) -> str:
    if LINK_MARK in bloque:
        return bloque
    return (bloque[: -len('<a class="mob-menu-cta"')]
            + f'<a href="/{SLUG}" class="mob-menu-link">Políticas Comerciales</a>\n    <a class="mob-menu-cta"')


# ── 3. Aviso junto a cada precio ─────────────────────────────────────────────
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
DENTRO = {"p", "li", "dd", "dt", "blockquote", "figcaption", "summary"}  # el aviso va dentro, al final
DESPUES = {"table", "div", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article"}  # el aviso va después
# Contenedores en fila (flex/grid) donde el aviso no cabe como hijo: va después del contenedor.
SUBIR = {"article-meta", "comp-table", "plan-head"}
SALTAR = {"script", "style", "title", "head", "noscript", "template", "textarea", "select", "option", "button", "nav"}


class Buscador(HTMLParser):
    """Encuentra los bloques que muestran un precio y dónde insertar el aviso."""

    def __init__(self, texto: str):
        super().__init__(convert_charrefs=True)
        self.texto = texto
        self.lineas = [0]
        for i, c in enumerate(texto):
            if c == "\n":
                self.lineas.append(i + 1)
        self.pila: list[list] = []  # [tag, marcado, es_aviso]
        self.inserciones: dict[int, bool] = {}  # posición → va dentro de un enlace

    def off(self) -> int:
        l, c = self.getpos()
        return self.lineas[l - 1] + c

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        clase = dict(attrs).get("class") or ""
        self.pila.append([tag, False, "aviso-politicas" in clase, clase.split()])

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        # cerrar hasta encontrar la etiqueta (HTML tolerante)
        idx = next((i for i in range(len(self.pila) - 1, -1, -1) if self.pila[i][0] == tag), None)
        if idx is None:
            return
        inicio = self.off()
        for t, marcado, *_ in reversed(self.pila[idx:]):
            if marcado and t == tag:
                en_enlace = any(e[0] == "a" for e in self.pila[:idx])
                if t in DENTRO:
                    self.inserciones[inicio] = en_enlace or self.pila[idx][0] == "a"
                else:
                    fin = self.texto.index(">", inicio) + 1
                    self.inserciones[fin] = en_enlace
        del self.pila[idx:]

    def handle_data(self, data):
        if not PRICE_RE.search(data):
            return
        if any(t in SALTAR or aviso for t, _, aviso, _c in self.pila):
            return
        for e in self.pila:
            if SUBIR & set(e[3]):
                e[1] = True
                return
        for i in range(len(self.pila) - 1, -1, -1):
            t = self.pila[i][0]
            if t in ("td", "th", "tr", "tbody", "thead"):
                # tabla: un aviso después de la tabla completa
                for j in range(i, -1, -1):
                    if self.pila[j][0] == "table":
                        self.pila[j][1] = True
                        return
            if t in DENTRO or t in DESPUES:
                self.pila[i][1] = True
                return


def avisos(t: str) -> str:
    t = AVISO_RE.sub("", t)
    b = Buscador(t)
    b.feed(t)
    b.close()
    for pos in sorted(b.inserciones, reverse=True):
        t = t[:pos] + (AVISO_SIN_ENLACE if b.inserciones[pos] else AVISO) + t[pos:]
    # Textos con precio armados en JavaScript ('<p>…$1.977.990…</p>')
    def js(m: re.Match) -> str:
        s = m.group(0)
        if not PRICE_RE.search(s) or "aviso-politicas" in s:
            return s
        return s[: -len("</p>'")] + AVISO + "</p>'"
    t = re.sub(r"'<p>[^'\n]*</p>'", js, t)
    # Modal de planes de Lumina: el precio se pinta con JavaScript
    t = t.replace('<div class="modal-price" id="mPrice">—</div>',
                  '<div class="modal-price" id="mPrice">—</div>' + AVISO, 1)
    return t


def estilos(t: str) -> str:
    t = CSS_RE.sub("", t)
    if "aviso-politicas" in t and "</head>" in t:
        t = t.replace("</head>", CSS + "\n</head>", 1)
    return t


def main() -> int:
    generar_pagina()
    con_aviso, cambiados = [], 0
    for p in sorted(SITE.rglob("*.html")):
        rel = p.relative_to(SITE).as_posix()
        if ".git" in p.parts or rel.startswith(("docs/", "scripts/", "node_modules/")):
            continue
        t0 = p.read_text(encoding="utf-8")
        t = enlazar(t0)
        if rel in UN_AVISO:
            if "data-politicas" not in t:
                raise SystemExit(f"{rel}: falta el aviso de «Antes de contratar»")
        elif rel not in CFG["excluir"]:
            t = avisos(t)
        t = estilos(t)
        if "data-politicas" in t:
            con_aviso.append(f"{rel} ({t.count('data-politicas')})")
        if t != t0:
            p.write_text(t, encoding="utf-8")
            cambiados += 1
    print(f"[{BRAND}] vigencia {VIGENCIA} · archivos cambiados: {cambiados}")
    print("Avisos:", *con_aviso, sep="\n  ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
