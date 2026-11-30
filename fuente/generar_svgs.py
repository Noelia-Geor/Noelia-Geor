# Genera las piezas SVG del perfil de GitHub con la identidad de noeliasotovega.tech
import base64, io, re, sys, html
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset
from PIL import Image

PORT = Path(r"C:/Users/Usuario/Desktop/Portfolio Noelia")
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

NAVY, NAVY2, NAVY3, LINE = "#0A1822", "#0F2230", "#152C3B", "#22394A"
CORAL, CYAN, GREEN, BLUE, VIOLET = "#FF7A45", "#3CC6DD", "#34D399", "#7FA6FF", "#B9A3FF"
FG, FG2, FG3 = "#EAF1F4", "#B4C3CC", "#7E909B"

E = html.escape

# ---------- fuentes ----------
BRICO = PORT / "assets/fonts/bricolage-var.woff2"
GEIST = PORT / "assets/fonts/geist-var.woff2"
_meas = {}
def mfont(path, wght):
    k = (str(path), wght)
    if k not in _meas:
        f = TTFont(path)
        axes = {a.axisTag: a for a in f["fvar"].axes}
        loc = {"wght": max(axes["wght"].minValue, min(axes["wght"].maxValue, wght))}
        f = instancer.instantiateVariableFont(f, loc)
        _meas[k] = (f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm)
    return _meas[k]

def tw(text, fam, size, wght=400, ls=0.0):
    cmap, hmtx, upm = mfont(BRICO if fam == "b" else GEIST, wght)
    w = 0
    for ch in text:
        g = cmap.get(ord(ch)) or cmap.get(32)
        w += hmtx[g][0]
    return w / upm * size + ls * len(text)

def wrap(text, fam, size, wght, maxw):
    lines, cur = [], ""
    for word in text.split(" "):
        t = (cur + " " + word).strip()
        if tw(t, fam, size, wght) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = word
    lines.append(cur)
    return lines

_static = {}
def static_font(fam, wght, chars):
    path = BRICO if fam == "b" else GEIST
    f = TTFont(path)
    axes = {a.axisTag: a for a in f["fvar"].axes}
    loc = {t: a.defaultValue for t, a in axes.items()}
    loc["wght"] = max(axes["wght"].minValue, min(axes["wght"].maxValue, wght))
    f = instancer.instantiateVariableFont(f, loc)
    opts = subset.Options(); opts.flavor = "woff2"; opts.layout_features = ["kern", "liga"]
    sb = subset.Subsetter(opts); sb.populate(text=chars + " "); sb.subset(f)
    buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
    return base64.b64encode(buf.getvalue()).decode()

def fonts_for(body):
    use = {}
    for m in re.finditer(r'<text [^>]*class="([bg])"[^>]*font-weight="(\d+)"[^>]*>(.*?)</text>', body):
        fam, w, inner = m.group(1), int(m.group(2)), m.group(3)
        for t in re.finditer(r'<tspan[^>]*font-weight="(\d+)"[^>]*>(.*?)</tspan>', inner):
            use.setdefault((fam, int(t.group(1))), set()).update(html.unescape(t.group(2)))
        plain = re.sub(r'<tspan[^>]*font-weight="\d+"[^>]*>.*?</tspan>', '', inner)
        plain = html.unescape(re.sub(r'<[^>]+>', '', plain))
        use.setdefault((fam, w), set()).update(plain)
    css = ""
    for (fam, w), chars in sorted(use.items()):
        b64 = static_font(fam, w, "".join(sorted(chars)))
        name = "Brico" if fam == "b" else "Geist"
        css += f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{b64}) format('woff2');font-weight:{w};}}"
    return css

BASE_CSS = """
.b{font-family:'Brico',system-ui,sans-serif}.g{font-family:'Geist','Segoe UI',system-ui,sans-serif}
@keyframes dash{to{stroke-dashoffset:-20}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
@keyframes ring{0%{r:5;opacity:.7}100%{r:14;opacity:0}}
.flow{stroke-dasharray:4 6;animation:dash 1.1s linear infinite}
.pulse{animation:pulse 2s ease-in-out infinite}
.ring{animation:ring 2s ease-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

def svg(w, h, body, css="", label=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{E(label)}">'
            f'<style>{fonts_for(body)}{BASE_CSS}{css}</style>{body}</svg>')

def text(x, y, s, fam="g", size=16, wght=400, fill=FG, ls=0, anchor="start", extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    l = f' letter-spacing="{ls}"' if ls else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{fam}" font-size="{size}" font-weight="{wght}" fill="{fill}"{l}{a}{extra}>{s}</text>'

# ---------- iconos ----------
idx = (PORT / "index.html").read_text(encoding="utf-8")
SYM = {m.group(1): m.group(2) for m in re.finditer(r'<symbol id="i-([a-z]+)" viewBox="0 0 24 24">(.*?)</symbol>', idx)}
SYM["send"] = '<path d="M22 2 11 13M22 2l-7 20-4-9-9-4z"/>'
def icon(name, x, y, s, color, sw=2):
    return (f'<svg x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{SYM[name]}</svg>')
def logo(name, x, y, s, color):
    p = PORT / f"assets/logos/{name}.svg"
    ds = re.findall(r'<path d="([^"]+)"', p.read_text(encoding="utf-8"))
    paths = "".join(f'<path d="{d}"/>' for d in ds)
    return f'<svg x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" viewBox="0 0 24 24" fill="{color}">{paths}</svg>'
def pngimg(name, x, y, s):
    b = base64.b64encode((PORT / f"assets/logos/{name}.png").read_bytes()).decode()
    return f'<image x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" href="data:image/png;base64,{b}"/>'
def linkedin(x, y, s, color):
    return (f'<svg x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" viewBox="0 0 24 24"><rect width="24" height="24" rx="4" fill="{color}"/>'
            f'<path d="M7 10v7M7 7v.01M11 17v-4a2 2 0 0 1 4 0v4M11 10v7" stroke="{NAVY}" stroke-width="2.4" stroke-linecap="round" fill="none"/></svg>')
def webp_b64(path, width, q=82):
    im = Image.open(path).convert("RGBA" if path.suffix == ".webp" else "RGB")
    if width and im.width != width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "WEBP", quality=q, method=6)
    return base64.b64encode(buf.getvalue()).decode(), im.size

def iconbox(kind, name, x, y, s, tint, color):
    out = f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{s*0.27:.1f}" fill="{tint}"/>'
    i = s * 0.58; o = (s - i) / 2
    out += (logo(name, x + o, y + o, i, color) if kind == "logo" else icon(name, x + o, y + o, i, color))
    return out

TINT = {"wa": ("rgba(37,211,102,.15)", "#25D366"), "blue": ("rgba(76,134,255,.16)", BLUE),
        "violet": ("rgba(155,123,255,.16)", VIOLET), "coral": ("rgba(255,122,69,.16)", CORAL),
        "green": ("rgba(52,211,153,.14)", GREEN), "cyan": ("rgba(60,198,221,.14)", CYAN)}

# ===================== HERO =====================
def hero():
    W, H = 1240, 620
    b = [f'<defs><radialGradient id="cg" cx="40%" cy="35%" r="70%"><stop offset="0" stop-color="#FF8A5B"/><stop offset="1" stop-color="#9C3A14"/></radialGradient>'
         f'<radialGradient id="glow1" cx="0" cy="1" r="1"><stop offset="0" stop-color="{CORAL}" stop-opacity=".22"/><stop offset=".55" stop-color="{CORAL}" stop-opacity="0"/></radialGradient>'
         f'<radialGradient id="glow2" cx=".78" cy=".45" r=".55"><stop offset="0" stop-color="#1B4A6B" stop-opacity=".55"/><stop offset="1" stop-color="#1B4A6B" stop-opacity="0"/></radialGradient>'
         f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset=".78" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
         f'<mask id="pm"><rect x="0" y="0" width="{W}" height="{H}" fill="url(#fade)"/></mask>'
         f'<clipPath id="cl"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>'
         f'<g clip-path="url(#cl)"><rect width="{W}" height="{H}" fill="{NAVY}"/>'
         f'<rect width="{W}" height="{H}" fill="url(#glow2)"/><rect width="{W}" height="{H}" fill="url(#glow1)"/>']
    X = 56
    # pastilla
    t1, t2 = "ABIERTA A OPORTUNIDADES", "ESPAÑA · REMOTO / HÍBRIDO"
    w1 = tw(t1, "g", 13, 650, 1.4); w2 = tw(t2, "g", 13, 500, 1.4)
    pw = 22 + 14 + w1 + 30 + w2 + 20
    b.append(f'<rect x="{X}" y="52" width="{pw:.0f}" height="36" rx="18" fill="rgba(255,255,255,.04)" stroke="{LINE}"/>')
    b.append(f'<circle cx="{X+22}" cy="70" r="5" fill="{GREEN}"/><circle cx="{X+22}" cy="70" r="5" fill="none" stroke="{GREEN}" class="ring"/>')
    b.append(text(X + 36, 74.5, t1, "g", 13, 650, FG, 1.4))
    sx = X + 36 + w1 + 15
    b.append(f'<line x1="{sx:.0f}" y1="61" x2="{sx:.0f}" y2="79" stroke="{LINE}"/>')
    b.append(text(sx + 15, 74.5, E(t2), "g", 13, 500, FG3, 1.4))
    # nombre y rol
    b.append(text(X, 156, "Noelia Soto Vega", "b", 42, 700, FG))
    b.append(f'<rect x="{X+1}" y="178" width="11" height="11" fill="{CYAN}"/>')
    b.append(text(X + 22, 188.5, "AI AUTOMATION ENGINEER", "g", 14.5, 600, "#C9D6DD", 2.6))
    # titular
    size = 60
    while tw("convierten conversaciones", "b", size, 800) > 600: size -= 1
    lh = size * 1.1; y0 = 268
    b.append(text(X, y0, "Agentes de IA que", "b", size, 800, FG, -0.8))
    b.append(text(X, y0 + lh, "convierten conversaciones", "b", size, 800, FG, -0.8))
    b.append(text(X, y0 + 2 * lh, f'en <tspan fill="{CORAL}">acciones reales.</tspan>', "b", size, 800, FG, -0.8))
    ly = y0 + 2 * lh + 54
    for i, ln in enumerate(wrap("Diseño, construyo y pruebo agentes y automatizaciones con n8n, LLMs, APIs y Supabase. GEOR está en producción y GeorLuna, en beta privada.", "g", 19.5, 400, 590)):
        b.append(text(X, ly + i * 30, E(ln), "g", 19.5, 400, FG2))
    # foto y círculo
    cx, cy = 958, 300
    b.append(f'<circle cx="{cx}" cy="{cy}" r="246" fill="none" stroke="{CYAN}" stroke-opacity=".13"/>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="182" fill="url(#cg)"/>')
    # líneas de flujo (detrás de la foto)
    nodes_l = [("logo", "whatsapp", "wa", "WhatsApp", "Conversación"), ("icon", "plug", "blue", "Evolution API", "Entrada y envío"),
               ("icon", "webhook", "violet", "Webhook", "Datos en tiempo real"), ("logo", "n8n", "coral", "n8n", "Orquesta el workflow")]
    nodes_r = [("icon", "spark", "blue", "LLM", "OpenAI"), ("icon", "tool", "violet", "Herramientas", "Whisper · validación"),
               ("icon", "db", "green", "Datos", "Google Sheets"), ("icon", "check", "coral", "Acción", "Resultado en el negocio")]
    NW = round(max(53 + max(tw(t, "g", 15, 600), tw(s, "g", 12, 400)) + 16 for _, _, _, t, s in nodes_l + nodes_r))
    NH = 54; LX, RX = 672, W - 20 - NW; YS = [96, 200, 304, 408]
    lxc, rxc = LX + 27, RX + 27
    b.append(f'<path d="M{lxc} {YS[0]+NH} V{YS[3]}" stroke="{CYAN}" stroke-opacity=".55" stroke-width="1.6" fill="none" class="flow"/>')
    b.append(f'<path d="M{rxc} {YS[0]+NH} V{YS[3]}" stroke="{CYAN}" stroke-opacity=".55" stroke-width="1.6" fill="none" class="flow"/>')
    b.append(f'<path d="M{LX+NW} {YS[3]+NH/2} C{cx} {YS[3]+120}, {cx+40} {YS[0]-60}, {RX} {YS[0]+NH/2}" stroke="{CYAN}" stroke-opacity=".5" stroke-width="1.6" fill="none" class="flow"/>')
    pb64, (pw_, ph_) = webp_b64(PORT / "assets/img/noelia-recorte.webp", 640, 86)
    PH = 500; PWd = PH * pw_ / ph_
    b.append(f'<image x="{cx-PWd/2:.1f}" y="{H-PH-14}" width="{PWd:.1f}" height="{PH}" href="data:image/webp;base64,{pb64}" mask="url(#pm)"/>')
    # nodos
    css = ""
    order = nodes_l + nodes_r
    for k, (nodes, nx) in enumerate(((nodes_l, LX), (nodes_r, RX))):
        for i, (kind, name, tint, t, s) in enumerate(nodes):
            y = YS[i]; n = k * 4 + i
            b.append(f'<rect x="{nx}" y="{y}" width="{NW}" height="{NH}" rx="13" fill="{NAVY2}" fill-opacity=".94" stroke="{LINE}" stroke-width="1.4" class="n n{n}"/>')
            tn, cl = TINT[tint]
            b.append(iconbox(kind, name, nx + 11, y + 11, 32, tn, cl))
            b.append(text(nx + 53, y + 25, E(t), "g", 15, 600, FG))
            b.append(text(nx + 53, y + 42, E(s), "g", 12, 400, FG3))
            hl = CORAL if n in (3, 7) else CYAN
            css += f".n{n}{{animation:glow{n} 8s infinite}}@keyframes glow{n}{{0%,{n*12.5:.1f}%{{stroke:{LINE}}}{n*12.5+3:.1f}%,{n*12.5+11:.1f}%{{stroke:{hl}}}{n*12.5+15:.1f}%,100%{{stroke:{LINE}}}}}"
    b.append("</g>")
    alt = "Noelia Soto Vega · AI Automation Engineer. Agentes de IA que convierten conversaciones en acciones reales."
    return svg(W, H, "".join(b), css, alt)

# ===================== BOTONES =====================
def button(label, kind, ic, primary):
    H = 48; fs = 16
    w = 20 + 20 + 10 + tw(label, "g", fs, 600) + 22
    fill = CORAL if primary else NAVY2
    stroke = CORAL if primary else "#35506A"
    col = "#FFFFFF" if primary else FG
    b = f'<rect x=".75" y=".75" width="{w-1.5:.1f}" height="{H-1.5}" rx="11" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    if kind == "logo": b += logo(ic, 20, 14, 20, col)
    elif kind == "in": b += linkedin(20, 14, 20, col)
    else: b += icon(ic, 20, 14, 20, col, 2.2)
    b += text(50, 30, E(label), "g", fs, 600, col)
    return svg(round(w), H, b, "", label)

BTNS = {
    "btn-portfolio": ("Ver portfolio", "icon", "globe", True),
    "btn-cv": ("Descargar CV", "icon", "download", False),
    "btn-linkedin": ("LinkedIn", "in", None, False),
    "btn-email": ("Email", "icon", "mail", False),
    "btn-codigo": ("Ver el código", "logo", "github", False),
    "btn-demo": ("Probar la demo", "logo", "whatsapp", True),
    "btn-arquitectura": ("Arquitectura completa", "icon", "flow", False),
    "btn-georluna": ("Ver GeorLuna", "icon", "globe", True),
    "btn-caso": ("Caso de estudio", "icon", "layers", False),
    "btn-escribeme": ("Escríbeme", "icon", "mail", True),
}

# ===================== chips =====================
def chip(x, y, label, lead=None, h=34, fs=14, bg=NAVY3, fg=FG, stroke=LINE):
    """lead: (kind, name, color) ; devuelve (svg, ancho)"""
    pad = 13; lw = 0; out = ""
    if lead: lw = 18 + 8
    w = pad + lw + tw(label, "g", fs, 500) + pad
    out += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{bg}" stroke="{stroke}"/>'
    if lead:
        k, n, c = lead; iy = y + (h - 18) / 2
        if k == "logo": out += logo(n, x + pad, iy, 18, c)
        elif k == "png": out += pngimg(n, x + pad, iy, 18)
        else: out += icon(n, x + pad, iy, 18, c, 2.2)
    out += text(x + pad + lw, y + h / 2 + fs * 0.36, E(label), "g", fs, 500, fg)
    return out, w

def chips_row(x, y, items, maxw, gap=10, h=34, fs=14):
    out = ""; cx = x; cy = y
    for it in items:
        label, lead = it if isinstance(it, tuple) else (it, None)
        s, w = chip(0, 0, label, lead, h, fs)
        if cx + w > x + maxw and cx > x:
            cx = x; cy += h + gap
        s, w = chip(cx, cy, label, lead, h, fs)
        out += s; cx += w + gap
    return out, cy + h

def card_open(W, H):
    return (f'<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="22" fill="{NAVY}" stroke="{LINE}" stroke-width="1.5"/>')

def status(x, y, label, color, tint):
    w = 16 + 14 + tw(label, "g", 12.5, 650, 1.5) + 16
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="32" rx="16" fill="{tint}"/>'
            f'<circle cx="{x+17}" cy="{y+16}" r="4.5" fill="{color}" class="pulse"/>'
            + text(x + 30, y + 20.5, E(label), "g", 12.5, 650, color, 1.5))

# ===================== GEOR =====================
def geor():
    W = 1240; X = 52; b = []
    b.append(status(X, 46, "EN PRODUCCIÓN · V3 DESDE EL 29/09/2026", GREEN, "rgba(52,211,153,.12)"))
    b.append(text(X, 140, "GEOR", "b", 54, 800, FG, -1))
    gx = X + tw("GEOR", "b", 54, 800) - 4 + 18
    b.append(text(gx, 140, "Agente de IA para WhatsApp", "b", 28, 600, FG2))
    y = 184
    for ln in wrap("Atiende el WhatsApp de un negocio: responde, detecta urgencias, avisa al equipo, recuerda citas y envía un reporte semanal. Nunca habla en grupos.", "g", 19, 400, W - 2 * X):
        b.append(text(X, y, E(ln), "g", 19, 400, FG2)); y += 29
    # tubería
    st = [("logo", "whatsapp", "wa", "WhatsApp", "Mensaje o nota de voz"), ("icon", "lock", "violet", "Webhook protegido", "Solo entra con clave"),
          ("logo", "n8n", "coral", "n8n", "Orquesta el flujo"), ("logo", "openai", "blue", "OpenAI", "Respuesta y acciones en JSON"),
          ("icon", "check", "green", "Validación", "Revisada en código"), ("icon", "send", "cyan", "Envío", "Responde o avisa al equipo")]
    py = y + 26; gap = 26; bw = (W - 2 * X - gap * 5) / 6; bh = 128
    css = ""
    for i, (k, n, tint, t, s) in enumerate(st):
        bx = X + i * (bw + gap)
        b.append(f'<rect x="{bx:.1f}" y="{py}" width="{bw:.1f}" height="{bh}" rx="14" fill="{NAVY2}" stroke="{LINE}" stroke-width="1.4" class="s s{i}"/>')
        tn, cl = TINT[tint]
        b.append(iconbox(k, n, bx + 16, py + 16, 38, tn, cl))
        b.append(text(bx + 16, py + 78, E(t), "g", 16, 600, FG))
        for j, ln in enumerate(wrap(s, "g", 13.5, 400, bw - 30)):
            b.append(text(bx + 16, py + 99 + j * 18, E(ln), "g", 13.5, 400, FG3))
        if i < 5:
            ax = bx + bw + 3; ay = py + bh / 2
            b.append(f'<path d="M{ax:.1f} {ay} H{ax+gap-6:.1f}" stroke="{CYAN}" stroke-width="1.8" class="flow"/>')
            b.append(f'<path d="M{ax+gap-11:.1f} {ay-4.5} L{ax+gap-6:.1f} {ay} L{ax+gap-11:.1f} {ay+4.5}" stroke="{CYAN}" stroke-width="1.8" fill="none" stroke-linecap="round"/>')
        hl = CORAL if i == 5 else CYAN
        p = i * 100 / 6
        css += f".s{i}{{animation:sg{i} 6s infinite}}@keyframes sg{i}{{0%,{p:.1f}%{{stroke:{LINE}}}{p+3:.1f}%,{p+14:.1f}%{{stroke:{hl}}}{p+19:.1f}%,100%{{stroke:{LINE}}}}}"
    y = py + bh + 46
    lab = lambda yy, s: text(X, yy, s, "g", 12.5, 650, CYAN, 1.6)
    b.append(lab(y + 22, "PROBADO CONTRA"))
    s, y2 = chips_row(X + 190, y, [(t, ("icon", "check", GREEN)) for t in ["Fuga del prompt", "Clave falsa en el webhook", "Mensajes de grupo", "Notas de voz"]], W - 2 * X - 190)
    b.append(s)
    y = y2 + 16
    b.append(lab(y + 22, "STACK"))
    s, y2 = chips_row(X + 190, y, [("n8n", ("logo", "n8n", "#EA4B71")), ("Evolution API", ("logo", "whatsapp", "#25D366")), ("OpenAI", ("logo", "openai", FG)),
                                   ("Whisper", ("icon", "spark", BLUE)), ("Google Sheets", ("logo", "googlesheets", "#34A853")), ("Webhooks", ("icon", "webhook", VIOLET)),
                                   ("Docker · VPS", ("logo", "docker", "#2496ED"))], W - 2 * X - 190)
    b.append(s)
    H = round(y2 + 48)
    return svg(W, H, card_open(W, H) + "".join(b), css, "GEOR, agente de IA para WhatsApp en producción: WhatsApp, webhook protegido, n8n, OpenAI con salida JSON, validación en código y envío.")

# ===================== GEORLUNA =====================
def georluna():
    W = 1240; X = 52; b = []
    FX = 640; FW = W - FX - 44
    b.append(status(X, 46, "BETA PRIVADA · DESDE SEPTIEMBRE DE 2026", CORAL, "rgba(255,122,69,.12)"))
    b.append(text(X, 140, "GeorLuna", "b", 54, 800, FG, -1))
    b.append(text(X, 180, "Workspace con IA para autónomos", "b", 24, 600, FG2))
    rows = [("PRODUCTO", "Clientes, tareas, agenda, correo, propuestas y facturación en un solo sitio."),
            ("IA", "Luna propone acciones en JSON; el servidor valida y la persona confirma."),
            ("DATOS", "Supabase y PostgreSQL: 139 migraciones SQL con seguridad por fila (RLS)."),
            ("INTEGRACIONES", "Google Calendar, Gmail y Outlook (OAuth) · Sentry · Resend."),
            ("CONSTRUIDO", "De extremo a extremo con desarrollo asistido por IA; arquitectura, revisión y pruebas mías.")]
    y = 228
    for k, v in rows:
        b.append(text(X, y, k, "g", 12, 650, CYAN, 1.6)); y += 23
        for ln in wrap(v, "g", 16.5, 400, FX - X - 40):
            b.append(text(X, y, E(ln), "g", 16.5, 400, FG2)); y += 24
        y += 14
    s, y2 = chips_row(X, y, [("Next.js", ("logo", "nextdotjs", FG)), ("TypeScript", ("logo", "typescript", "#3178C6")), ("Supabase", ("logo", "supabase", "#3ECF8E")),
                             ("OpenAI", ("logo", "openai", FG)), ("Anthropic", ("logo", "anthropic", "#D97757"))], FX - X - 40, 9, 32, 13.5)
    b.append(s)
    # dos ventanas de navegador con capturas reales
    FY = 50; BAR = 38
    for k, (shot, url) in enumerate((("georluna-hoy-3200.webp", "georluna.com · Hoy"), ("georluna-negocio-3200.webp", "georluna.com · Negocio"))):
        ib64, (iw, ih) = webp_b64(PORT / f"assets/img/{shot}", 1150, 78)
        IH = FW * ih / iw; FH = BAR + IH
        b.append(f'<defs><clipPath id="sc{k}"><rect x="{FX}" y="{FY+BAR}" width="{FW}" height="{IH:.1f}"/></clipPath></defs>')
        b.append(f'<rect x="{FX}" y="{FY}" width="{FW}" height="{FH:.1f}" rx="14" fill="{NAVY2}"/>')
        for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
            b.append(f'<circle cx="{FX+22+i*18}" cy="{FY+19}" r="5.5" fill="{c}" fill-opacity=".85"/>')
        uw = 230; b.append(f'<rect x="{FX+FW/2-uw/2:.0f}" y="{FY+8}" width="{uw}" height="22" rx="11" fill="{NAVY3}"/>')
        b.append(text(FX + FW / 2, FY + 23.5, E(url), "g", 12, 500, FG3, 0, "middle"))
        b.append(f'<image x="{FX}" y="{FY+BAR}" width="{FW}" height="{IH:.1f}" href="data:image/webp;base64,{ib64}" clip-path="url(#sc{k})"/>')
        b.append(f'<rect x="{FX}" y="{FY}" width="{FW}" height="{FH:.1f}" rx="14" fill="none" stroke="#35506A" stroke-width="1.4"/>')
        FY = FY + FH + 22
    b.append(text(FX, FY + 4, "Capturas reales con datos de ejemplo.", "g", 12.5, 400, FG3))
    H = round(max(y2, FY + 4) + 46)
    return svg(W, H, card_open(W, H) + "".join(b), "", "GeorLuna, workspace con IA para autónomos, en beta privada. Captura de la pantalla Hoy.")

# ===================== RECORRIDO =====================
def recorrido():
    W = 1240; X = 52; b = []
    b.append(text(X, 92, "No empecé automatizando procesos.", "b", 38, 700, FG, -0.6))
    b.append(text(X, 140, f'<tspan fill="{CORAL}">Empecé trabajando dentro de ellos.</tspan>', "b", 38, 700, FG, -0.6))
    ly = 212
    b.append(f'<line x1="{X}" y1="{ly}" x2="{W-X}" y2="{ly}" stroke="{LINE}" stroke-width="2"/>')
    b.append(f'<line x1="{X+760}" y1="{ly}" x2="{W-X}" y2="{ly}" stroke="{CORAL}" stroke-width="2" stroke-opacity=".7" class="flow"/>')
    cols = [("2020 — 2025", "Calidad y Operaciones", "Sector industrial · País Vasco y Canarias",
             "Logística y producción, también con almacenes automatizados. Control de calidad, trazabilidad, incidencias y formación de nuevas incorporaciones.", FG3),
            ("2026", "Formación en IA aplicada", "4Geeks Academy · EADIC Canarias / EOI",
             "AI Engineering Program (en curso) y Transformación Digital y Agentes IA (146 horas).", CYAN),
            ("2026 — Actualidad", "AI Automation Engineer", "GeorLabs · proyecto propio · Remoto",
             "Diseño, construyo, pruebo y despliego agentes y automatizaciones para pymes: GEOR en producción y GeorLuna en beta privada.", CORAL)]
    cw = (W - 2 * X - 2 * 40) / 3; ymax = 0
    for i, (when, title, meta, desc, dot) in enumerate(cols):
        x = X + i * (cw + 40)
        if i == 2:
            b.append(f'<circle cx="{x+8}" cy="{ly}" r="7" fill="none" stroke="{CORAL}" class="ring"/>')
        b.append(f'<circle cx="{x+8}" cy="{ly}" r="7" fill="{dot}" stroke="{NAVY}" stroke-width="3"/>')
        y = ly + 48
        b.append(text(x, y, E(when), "g", 14, 650, dot if i else FG2, 1)); y += 34
        b.append(text(x, y, E(title), "b", 25, 700, FG)); y += 27
        b.append(text(x, y, E(meta), "g", 14.5, 500, FG3)); y += 30
        for ln in wrap(desc, "g", 16, 400, cw - 10):
            b.append(text(x, y, E(ln), "g", 16, 400, FG2)); y += 24
        ymax = max(ymax, y)
    y = ymax + 26
    # cómo trabajo
    q1 = "Uso IA para acelerar el desarrollo."; q2 = "Yo diseño la arquitectura, integro, pruebo y valido lo que llega a producción."
    bxw = W - 2 * X
    b.append(f'<rect x="{X}" y="{y}" width="{bxw}" height="96" rx="14" fill="{NAVY2}"/><rect x="{X}" y="{y}" width="5" height="96" rx="2.5" fill="{CORAL}"/>')
    b.append(text(X + 32, y + 36, "CÓMO TRABAJO", "g", 12, 650, CYAN, 1.6))
    b.append(text(X + 32, y + 68, f'{E(q1)} <tspan fill="{FG}" font-weight="600">{E(q2)}</tspan>', "g", 19, 400, FG2))
    H = round(y + 96 + 48)
    return svg(W, H, card_open(W, H) + "".join(b), "", "Recorrido: de calidad y operaciones industriales (2020-2025) a AI Automation Engineer en GeorLabs (2026).")

# ===================== STACK =====================
def stack():
    W = 1240; X = 52; b = []
    cats = [("IA Y LLMS", [("OpenAI", ("logo", "openai", FG)), ("Claude", ("logo", "claude", "#D97757")), ("Groq", ("png", "groq", None)), ("Whisper", ("icon", "spark", BLUE)), "JSON validado", "Prompt engineering"]),
            ("AUTOMATIZACIÓN", [("n8n", ("logo", "n8n", "#EA4B71")), ("Webhooks", ("icon", "webhook", VIOLET)), "APIs REST", "pg_cron", "Edge Functions"]),
            ("DATOS", [("Supabase", ("logo", "supabase", "#3ECF8E")), ("PostgreSQL", ("logo", "postgresql", "#6E9BE8")), "SQL", "RLS"]),
            ("INTEGRACIONES", [("Evolution API", ("logo", "whatsapp", "#25D366")), ("Google APIs", ("logo", "google", "#4285F4")), "Outlook", ("Postmark", ("png", "postmark", None))]),
            ("DESARROLLO", [("TypeScript", ("logo", "typescript", "#3178C6")), ("Next.js", ("logo", "nextdotjs", FG)), ("Git", ("logo", "git", "#F05032")), ("GitHub", ("logo", "github", FG)), ("Python · básico", ("logo", "python", "#5A9FD4"))]),
            ("INFRAESTRUCTURA", [("Docker", ("logo", "docker", "#2496ED")), "VPS", ("EasyPanel", ("png", "easypanel", None)), ("GitHub Actions", ("logo", "githubactions", "#2088FF")), ("Sentry", ("logo", "sentry", "#B7A5FF")), ("Resend", ("logo", "resend", FG))]),
            ("DESARROLLO ASISTIDO POR IA", [("Claude Code", ("logo", "claude", "#D97757")), ("Claude", ("logo", "anthropic", FG)), "ChatGPT"]),
            ("OFIMÁTICA Y COMERCIO", [("Google Sheets", ("logo", "googlesheets", "#34A853")), "Excel", "Shopify"])]
    cols = 4; gap = 30; cw = (W - 2 * X - gap * (cols - 1)) / cols
    y0 = 52; rowmax = y0
    for r in range(2):
        yb = rowmax if r else y0
        nxt = yb
        for c in range(cols):
            name, items = cats[r * cols + c]
            x = X + c * (cw + gap)
            b.append(text(x, yb + 14, E(name), "g", 12, 650, CYAN, 1.5))
            b.append(f'<line x1="{x}" y1="{yb+26}" x2="{x+cw:.1f}" y2="{yb+26}" stroke="{LINE}"/>')
            s, ye = chips_row(x, yb + 40, items, cw, 8, 32, 13.5)
            b.append(s); nxt = max(nxt, ye)
        rowmax = nxt + 40
    H = round(rowmax + 12)
    return svg(W, H, card_open(W, H) + "".join(b), "", "Stack técnico: OpenAI, Claude, Groq, Whisper, n8n, webhooks, APIs REST, Supabase, PostgreSQL, Evolution API, Google APIs, TypeScript, Next.js, Git, Docker, VPS, EasyPanel, GitHub Actions, Sentry, Resend.")

# ===================== CONTACTO =====================
def contacto():
    W = 1240; X = 52; H = 250; b = []
    b.append(f'<defs><radialGradient id="cgl" cx="1" cy="1" r=".9"><stop offset="0" stop-color="{CORAL}" stop-opacity=".2"/><stop offset="1" stop-color="{CORAL}" stop-opacity="0"/></radialGradient></defs>')
    b.append(card_open(W, H)); b.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="22" fill="url(#cgl)"/>')
    b.append(text(X, 70, "CONTACTO", "g", 12.5, 650, CYAN, 1.6))
    b.append(text(X, 122, "Si tu equipo necesita que la IA haga cosas", "b", 38, 700, FG, -0.6))
    b.append(text(X, 170, f'—no solo que las diga—, <tspan fill="{CORAL}">hablemos.</tspan>', "b", 38, 700, FG, -0.6))
    b.append(text(X, 212, "Las Palmas de Gran Canaria · Remoto / Híbrido", "g", 16, 400, FG3))
    rx = W - X; ys = [92, 132, 172]
    for (k, n, c), t, yy in zip((("icon", "mail", CORAL), ("in", None, FG), ("icon", "globe", CYAN)),
                               ("noeliasotovega95@gmail.com", "in/noeliasotovega", "noeliasotovega.tech"), ys):
        wt = tw(t, "g", 17, 500)
        b.append(text(rx, yy + 5, E(t), "g", 17, 500, FG2, 0, "end"))
        ix = rx - wt - 32
        b.append(linkedin(ix, yy - 12, 20, FG) if k == "in" else icon(n, ix, yy - 12, 20, c, 2))
    return svg(W, H, "".join(b), "", "Contacto: noeliasotovega95@gmail.com · in/noeliasotovega · noeliasotovega.tech")

files = {"hero.svg": hero(), "geor.svg": geor(), "georluna.svg": georluna(), "recorrido.svg": recorrido(),
         "stack.svg": stack(), "contacto.svg": contacto()}
for k, v in BTNS.items(): files[k + ".svg"] = button(*v)
for k, v in files.items():
    (OUT / k).write_text(v, encoding="utf-8")
    print(f"{k:24} {len(v.encode())//1024:5d} KB")
