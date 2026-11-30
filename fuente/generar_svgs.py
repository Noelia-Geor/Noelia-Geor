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
        b.append(text(bx + 16, py + 78, E(t), "g", 15, 600, FG))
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

# =====================================================================
# Versión 2 (30/11): portada «Conversación» sin foto + cuerpo «Dossier»
# =====================================================================
INK, INK2, INK3 = "#0B1620", "#33434F", "#586873"
CORAL_INK, CYAN_INK, PORC, RULE, BD = "#B8461A", "#0E7489", "#F7F5F0", "#DAD5C9", "#E2DED4"
WA_TXT, WA_GRAY = "#111B21", "#667781"

def ticks(x, y, col="#53BDEB"):
    return (f'<path d="M{x} {y} l2.6 2.6 l5-5.6 M{x+5} {y+2.2} l0.4 0.4 l5-5.6" fill="none" stroke="{col}" '
            f'stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>')

ACTS = [("icon", "spark", "blue", "Audio entendido", "Whisper transcribe la nota de voz", "a1", 10),
        ("logo", "googlesheets", "green", "Cita guardada", "Jueves 17:30 en Google Sheets", "a2", 52),
        ("logo", "whatsapp", "wa", "Aviso al equipo", "Nueva cita por WhatsApp interno", "a3", 58),
        ("icon", "bolt", "coral", "Recordatorio listo", "Sale el miércoles a las 17:30", "a4", 64)]

def build_phone(b, PX, PY):
    """Teléfono con la conversación de ejemplo; dibuja en b (coordenadas absolutas)."""
    PW, PH = 322, 612; IX, IY, IW, IH = PX + 9, PY + 9, PW - 18, PH - 18
    b.append(f'<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="44" fill="#1B2A35" filter="url(#sh)"/>')
    b.append(f'<defs><clipPath id="scr"><rect x="{IX}" y="{IY}" width="{IW}" height="{IH}" rx="36"/></clipPath></defs><g clip-path="url(#scr)">')
    b.append(f'<rect x="{IX}" y="{IY}" width="{IW}" height="{IH}" fill="#EFEAE2"/>')
    b.append(f'<rect x="{IX}" y="{IY}" width="{IW}" height="74" fill="#F0F2F5"/>')
    b.append(f'<circle cx="{IX+34}" cy="{IY+44}" r="18" fill="{NAVY}"/>' + text(IX + 34, IY + 49.5, "G", "b", 15, 800, CORAL, 0, "middle"))
    b.append(text(IX + 62, IY + 40, "Tu negocio", "g", 15, 600, WA_TXT)); b.append(text(IX + 62, IY + 57, "en línea", "g", 12, 400, WA_GRAY))
    MAXT = 200; queue = []; st = {"by": 0}
    def draw(out, lines_svg, w, h, time, cls):
        by = st["by"]
        bx = IX + IW - 12 - w if out else IX + 12
        fill = "#D9FDD3" if out else "#FFFFFF"
        g = f'<g class="{cls}"><rect x="{bx}" y="{by+1}" width="{w}" height="{h}" rx="9" fill="rgba(11,20,26,.10)"/><rect x="{bx}" y="{by}" width="{w}" height="{h}" rx="9" fill="{fill}"/>'
        g += lines_svg(bx, by)
        g += text(bx + w - 10 - (14 if out else 0), by + h - 7, time, "g", 10.5, 400, WA_GRAY, 0, "end")
        if out: g += ticks(bx + w - 21, by + h - 12)
        b.append(g + "</g>"); st["by"] = by + h + 8
    def textbubble(out, msg, time, cls):
        lines = wrap(msg, "g", 14, 400, MAXT)
        tw_ = max(tw(l, "g", 14, 400) for l in lines)
        meta = 46 if out else 34
        single = len(lines) == 1 and tw_ + meta + 8 <= MAXT + 20
        w = (tw_ + meta + 20) if single else max(tw_, 120) + 20
        h = 34 if single else 12 + len(lines) * 19.5 + 18
        ls = lambda bx, byy: "".join(text(bx + 10, byy + 22 + i * 19.5, E(l), "g", 14, 400, WA_TXT) for i, l in enumerate(lines))
        queue.append((out, ls, w, h, time, cls))
    def voice(bx, byy):
        s = f'<path d="M{bx+12} {byy+13} l11 7 l-11 7z" fill="#54656F"/>'
        hs = [6, 10, 16, 8, 20, 12, 6, 14, 18, 8, 4, 10, 16, 6, 12, 8, 5, 9, 13, 7]
        for i, hh in enumerate(hs): s += f'<rect x="{bx+32+i*6}" y="{byy+20-hh/2}" width="2.4" height="{hh}" rx="1.2" fill="#8696A0"/>'
        s += text(bx + 32 + len(hs) * 6 + 6, byy + 24, "0:09", "g", 11, 400, WA_GRAY)
        for i, l in enumerate(wrap("«Hola, ¿tenéis hueco el jueves por la tarde?»", "g", 12.5, 400, 196)):
            s += text(bx + 10, byy + 50 + i * 17, E(l), "g", 12.5, 400, "#54656F")
        return s
    queue.append((False, voice, 222, 88, "17:02", "c1"))
    textbubble(True, "¡Hola! El jueves tengo libre a las 17:30. ¿Te lo reservo a tu nombre?", "17:02", "c2")
    textbubble(False, "Sí, perfecto", "17:03", "c3")
    textbubble(True, "Hecho: jueves a las 17:30. Te lo recuerdo el día antes.", "17:03", "c4")
    textbubble(False, "¡Gracias!", "17:03", "c5")
    fy = IY + IH - 56
    st["by"] = fy - 16 - (sum(q[3] + 8 for q in queue) - 8)
    by = st["by"]
    b.append(f'<rect x="{IX+IW/2-26}" y="{by-34}" width="52" height="22" rx="7" fill="#FFFFFF" fill-opacity=".9"/>' + text(IX + IW / 2, by - 19, "HOY", "g", 11, 500, WA_GRAY, 0.6, "middle"))
    for q in queue: draw(*q)
    b.append(f'<rect x="{IX+10}" y="{fy}" width="{IW-66}" height="42" rx="21" fill="#FFFFFF"/>' + text(IX + 28, fy + 26, "Mensaje", "g", 14, 400, "#8696A0"))
    b.append(f'<circle cx="{IX+IW-31}" cy="{fy+21}" r="21" fill="#00A884"/>' + icon("send", IX + IW - 40, fy + 12, 18, "#FFFFFF", 2.2))
    b.append("</g>")
    return PW, PH

def chat_css():
    css = ""
    for k, n, tint, t, s, cls, start in ACTS:
        hl = CORAL if cls == "a4" else CYAN
        css += (f".{cls}{{animation:{cls} 12s infinite}}@keyframes {cls}{{0%,{start}%{{opacity:.38}}{start+3}%,93%{{opacity:1}}98%,100%{{opacity:.38}}}}"
                f".{cls}b{{animation:{cls}b 12s infinite}}@keyframes {cls}b{{0%,{start}%{{stroke:{LINE}}}{start+3}%,{start+14}%{{stroke:{hl}}}{start+20}%,100%{{stroke:{LINE}}}}}")
    for cls, start in (("c1", 3), ("c2", 20), ("c3", 34), ("c4", 46), ("c5", 66)):
        css += (f".{cls}{{animation:{cls} 12s infinite}}@keyframes {cls}{{0%,{start}%{{opacity:0;transform:translateY(8px)}}"
                f"{start+3}%,93%{{opacity:1;transform:translateY(0)}}98%,100%{{opacity:0;transform:translateY(0)}}}}")
    return css

def act_card(b, k, n, tint, t, s, cls, x, y, w, ts, ss):
    pad = round(ts * 0.9); ib = round(ts * 2.2)
    sl = wrap(s, "g", ss, 400, w - ib - pad * 3)
    hh = round(pad * 2 + ts * 1.25 + len(sl) * ss * 1.35)
    hl_box = f'<rect x="{x}" y="{y}" width="{w}" height="{hh}" rx="{round(ts*0.9)}" fill="{NAVY2}" stroke="{LINE}" stroke-width="1.4" class="{cls}b"/>'
    tn, cl = TINT[tint]
    g = f'<g class="{cls}">{hl_box}' + iconbox(k, n, x + pad, y + (hh - ib) / 2, ib, tn, cl)
    tx = x + pad * 2 + ib
    g += text(tx, y + pad + ts * 0.95, E(t), "g", ts, 600, FG)
    for i, l in enumerate(sl): g += text(tx, y + pad + ts * 1.25 + ss * 1.05 + i * ss * 1.35, E(l), "g", ss, 400, FG3)
    b.append(g + "</g>")
    return hh

def chat_bg(b, W, H):
    b.append(f'<defs><radialGradient id="g1" cx="0" cy="1" r="1"><stop offset="0" stop-color="{CORAL}" stop-opacity=".2"/><stop offset=".55" stop-color="{CORAL}" stop-opacity="0"/></radialGradient>'
             f'<radialGradient id="g2" cx="1" cy="0" r=".9"><stop offset="0" stop-color="#1A4766" stop-opacity=".85"/><stop offset="1" stop-color="#1A4766" stop-opacity="0"/></radialGradient>'
             f'<clipPath id="cl"><rect width="{W}" height="{H}" rx="22"/></clipPath>'
             f'<filter id="sh" x="-30%" y="-20%" width="160%" height="150%"><feDropShadow dx="0" dy="30" stdDeviation="28" flood-color="#000" flood-opacity=".55"/></filter></defs>'
             f'<g clip-path="url(#cl)"><rect width="{W}" height="{H}" fill="{NAVY}"/><rect width="{W}" height="{H}" fill="url(#g2)"/><rect width="{W}" height="{H}" fill="url(#g1)"/>')

def pill(b, X, Y, fs):
    t1, t2 = "ABIERTA A OPORTUNIDADES", "REMOTO / HÍBRIDO"
    ls = fs * 0.11; w1 = tw(t1, "g", fs, 600, ls); w2 = tw(t2, "g", fs, 500, ls)
    h = round(fs * 2.7); pw = h + w1 + fs * 2.4 + w2 + fs * 1.4; cy = Y + h / 2
    b.append(f'<rect x="{X}" y="{Y}" width="{pw:.0f}" height="{h}" rx="{h/2}" fill="rgba(255,255,255,.04)" stroke="{LINE}"/>')
    b.append(f'<circle cx="{X+h*0.58:.1f}" cy="{cy}" r="{fs*0.36:.1f}" fill="{GREEN}"/><circle cx="{X+h*0.58:.1f}" cy="{cy}" r="{fs*0.4:.1f}" fill="none" stroke="{GREEN}" class="ring"/>')
    b.append(text(X + h, cy + fs * 0.36, t1, "g", fs, 600, FG, ls)); sx = X + h + w1 + fs * 1.2
    b.append(f'<line x1="{sx:.0f}" y1="{cy-fs*0.65:.1f}" x2="{sx:.0f}" y2="{cy+fs*0.65:.1f}" stroke="{LINE}"/>')
    b.append(text(sx + fs * 1.2, cy + fs * 0.36, E(t2), "g", fs, 500, FG3, ls))
    return Y + h

def hero_chat():
    W, H = 1240, 680; X = 60; b = []
    chat_bg(b, W, H)
    b.append(text(X, 104, "Noelia Soto Vega", "b", 40, 700, "#F3F6F7", -0.4))
    b.append(text(X, 138, "AI Automation Engineer", "g", 19, 500, CYAN))
    size = 54
    while tw("convierten conversaciones", "b", size, 800, -1.2) > 462: size -= 1
    lh = round(size * 1.08); y0 = 226
    b.append(text(X, y0, "Agentes de IA que", "b", size, 800, "#F3F6F7", -1.2))
    b.append(text(X, y0 + lh, "convierten conversaciones", "b", size, 800, "#F3F6F7", -1.2))
    b.append(text(X, y0 + 2 * lh, f'en <tspan fill="{CORAL}">acciones reales.</tspan>', "b", size, 800, "#F3F6F7", -1.2))
    y = y0 + 2 * lh + 50
    for ln in wrap("Un cliente escribe o manda un audio. El agente lo entiende, responde y deja el trabajo hecho en el negocio.", "g", 18.5, 400, 450):
        b.append(text(X, y, E(ln), "g", 18.5, 400, FG2)); y += 28
    y += 18
    b.append(f'<circle cx="{X+5}" cy="{y-5}" r="4.5" fill="{GREEN}"/><circle cx="{X+5}" cy="{y-5}" r="5" fill="none" stroke="{GREEN}" class="ring"/>')
    b.append(text(X + 18, y, "Abierta a oportunidades · España, en remoto o híbrido", "g", 14.5, 400, FG2))
    b.append(text(X, H - 42, "Ejemplo de conversación con GEOR, el agente que tengo en producción.", "g", 13.5, 400, FG3))
    PX, PY = 552, 34
    PW, PH = build_phone(b, PX, PY)
    AX, AW = 918, 266; ay = 120
    for k, n, tint, t, s, cls, start in ACTS:
        hh = act_card(b, k, n, tint, t, s, cls, AX, ay, AW, 15.5, 12.5)
        b.append(f'<line x1="{PX+PW+2}" y1="{ay+hh/2}" x2="{AX-2}" y2="{ay+hh/2}" stroke="{CYAN}" stroke-opacity=".55" stroke-width="1.6" class="flow"/>')
        ay += hh + 20
    b.append("</g>")
    alt = "Noelia Soto Vega · AI Automation Engineer. Agentes de IA que convierten conversaciones en acciones reales: ejemplo de GEOR en WhatsApp."
    return svg(W, H, "".join(b), chat_css(), alt)

def hero_chat_movil():
    W = 720; X = 40; CW = W - 2 * X; b = []; body = []
    y = 96
    body.append(text(X, y, "Noelia Soto Vega", "b", 58, 700, "#F3F6F7", -0.6)); y += 46
    body.append(text(X, y, "AI Automation Engineer", "g", 28, 500, CYAN)); y += 100
    size = 72
    while tw("convierten conversaciones", "b", size, 800, -1.6) > CW: size -= 1
    lh = round(size * 1.08)
    body.append(text(X, y, "Agentes de IA que", "b", size, 800, "#F3F6F7", -1.6))
    body.append(text(X, y + lh, "convierten conversaciones", "b", size, 800, "#F3F6F7", -1.6))
    body.append(text(X, y + 2 * lh, f'en <tspan fill="{CORAL}">acciones reales.</tspan>', "b", size, 800, "#F3F6F7", -1.6))
    y += 2 * lh + 66
    for ln in wrap("Un cliente escribe o manda un audio. El agente lo entiende, responde y deja el trabajo hecho en el negocio.", "g", 28, 400, CW):
        body.append(text(X, y, E(ln), "g", 28, 400, FG2)); y += 42
    y += 22
    body.append(f'<circle cx="{X+8}" cy="{y-8}" r="7" fill="{GREEN}"/>')
    for ln in wrap("Abierta a oportunidades · España, en remoto o híbrido", "g", 22, 400, MCW - 30 if False else 610):
        body.append(text(X + 26, y, E(ln), "g", 22, 400, FG2)); y += 32
    y += 30
    sc = 1.55; pw, ph = 322 * sc, 612 * sc
    tx = (W - pw) / 2; ty = y
    phone = []; build_phone(phone, 0, 0)
    body.append(f'<g transform="translate({tx:.1f} {ty:.1f}) scale({sc})">' + "".join(phone) + "</g>")
    y = ty + ph + 44
    cw2 = (CW - 20) / 2; hs = []
    tmp = []
    for i, a in enumerate(ACTS):
        hs.append(act_card(tmp, *a[:6], 0, 0, cw2, 21.5, 19))
    rowh = [max(hs[0], hs[1]), max(hs[2], hs[3])]
    for i, a in enumerate(ACTS):
        r, c = divmod(i, 2)
        act_card(body, *a[:6], X + c * (cw2 + 20), y + (rowh[0] + 20 if r else 0), cw2, 21.5, 19)
    y += rowh[0] + rowh[1] + 20 + 54
    for ln in wrap("Ejemplo de conversación con GEOR, el agente que tengo en producción.", "g", 20, 400, CW):
        body.append(text(X, y, E(ln), "g", 20, 400, FG3)); y += 30
    H = round(y + 30)
    chat_bg(b, W, H); b.extend(body); b.append("</g>")
    return svg(W, H, "".join(b), chat_css(), "Noelia Soto Vega · AI Automation Engineer. Agentes de IA que convierten conversaciones en acciones reales.")


# ---------- dossier ----------
def dossier_open(W, H):
    return f'<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="22" fill="{PORC}" stroke="{BD}" stroke-width="1.5"/>'

def dhead(b, x, y, w, label):
    lw = tw(label, "g", 13.5, 600, 3.2)
    b.append(text(x, y, E(label), "g", 13.5, 600, INK, 3.2))
    b.append(f'<rect x="{x+lw+14:.1f}" y="{y-5}" width="{w-lw-14:.1f}" height="1.5" fill="#C9C4B8"/>')
    return y + 44

def dossier_proyectos():
    W = 1240; X = 64; LW = 700; RX = 820; RW = 356; b = []
    b.append('<defs><filter id="sh" x="-10%" y="-10%" width="120%" height="140%"><feDropShadow dx="0" dy="16" stdDeviation="16" flood-color="#0A1822" flood-opacity=".16"/></filter></defs>')
    y = dhead(b, X, 72, LW, "PROYECTOS CONSTRUIDOS")
    def proj(y, title, pre, em, post, rows):
        y += 6; b.append(text(X, y, E(title), "b", 31, 700, INK, -0.5)); y += 32
        w1 = tw(pre, "g", 16.5, 400); w2 = tw(em, "g", 16.5, 600)
        b.append(text(X, y, E(pre), "g", 16.5, 400, INK3) + text(X + w1, y, E(em), "g", 16.5, 600, CORAL_INK) + text(X + w1 + w2, y, E(post), "g", 16.5, 400, INK3))
        y += 34
        for k, v in rows:
            b.append(text(X, y, k, "g", 12.5, 600, CYAN_INK, 1.8))
            for i, ln in enumerate(wrap(v, "g", 17, 400, LW - 160)):
                b.append(text(X + 160, y + i * 26, E(ln), "g", 17, 400, INK2))
            y += len(wrap(v, "g", 17, 400, LW - 160)) * 26 + 10
        return y
    y = proj(y, "GEOR — Agente de IA para WhatsApp", "GeorLabs · ", "En producción · v3 desde el 29/09/2026", " · código en GitHub",
             [("QUÉ HACE", "Atiende el WhatsApp de un negocio: responde, detecta urgencias, avisa al equipo, recuerda citas y envía un reporte semanal."),
              ("ARQUITECTURA", "Webhook protegido → n8n → OpenAI (respuesta y acciones en JSON) → validación en código → envío."),
              ("PRUEBAS", "Fuga del prompt, clave falsa en el webhook, grupos y notas de voz.")])
    # tubería
    y += 8; ph_ = 70
    b.append(f'<rect x="{X}" y="{y}" width="{LW}" height="{ph_}" rx="14" fill="#FFFFFF" stroke="{BD}"/>')
    steps = [("WhatsApp", "mensaje o audio"), ("Webhook", "con clave"), ("n8n", "orquesta"), ("OpenAI", "JSON"), ("Validación", "en código"), ("Envío", "o aviso")]
    cw = LW / 6
    for i, (a, s) in enumerate(steps):
        cx = X + cw * i + cw / 2
        b.append(text(cx, y + 32, E(a), "g", 15, 600, INK, 0, "middle")); b.append(text(cx, y + 51, E(s), "g", 12.5, 400, INK3, 0, "middle"))
        if i: b.append(f'<path d="M{X+cw*i-6:.1f} {y+30} h10 m-4 -4 l4 4 l-4 4" fill="none" stroke="{CORAL}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    y += ph_ + 30
    b.append(text(X, y, "n8n · Evolution API · OpenAI · Whisper · Google Sheets · Webhooks · VPS", "g", 15.5, 600, CYAN_INK)); y += 62
    y = proj(y, "GeorLuna — Workspace con IA para autónomos", "Producto propio · ", "Beta privada desde septiembre de 2026", " · georluna.com",
             [("PRODUCTO", "Clientes, tareas, agenda, correo, propuestas y facturación."),
              ("IA", "Luna propone acciones en JSON; el servidor valida y la persona confirma."),
              ("DATOS", "Supabase y PostgreSQL: 139 migraciones SQL con seguridad por fila (RLS).")])
    y += 12
    ib64, (iw, ih) = webp_b64(PORT / "assets/img/georluna-hoy-3200.webp", 1400, 80)
    BAR = 34; IHh = LW * ih / iw
    b.append(f'<g filter="url(#sh)"><rect x="{X}" y="{y}" width="{LW}" height="{BAR+IHh:.1f}" rx="12" fill="#FFFFFF"/></g>')
    b.append(f'<defs><clipPath id="sc"><rect x="{X}" y="{y}" width="{LW}" height="{BAR+IHh:.1f}" rx="12"/></clipPath></defs><g clip-path="url(#sc)">')
    b.append(f'<rect x="{X}" y="{y}" width="{LW}" height="{BAR}" fill="#EFEDE7"/>')
    for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")): b.append(f'<circle cx="{X+18+i*16}" cy="{y+17}" r="5" fill="{c}"/>')
    b.append(f'<rect x="{X+LW/2-110}" y="{y+7}" width="220" height="20" rx="10" fill="#FFFFFF"/>' + text(X + LW / 2, y + 21.5, "georluna.com · Hoy", "g", 11.5, 500, INK3, 0, "middle"))
    b.append(f'<image x="{X}" y="{y+BAR}" width="{LW}" height="{IHh:.1f}" href="data:image/webp;base64,{ib64}"/></g>')
    b.append(f'<rect x="{X}" y="{y}" width="{LW}" height="{BAR+IHh:.1f}" rx="12" fill="none" stroke="{BD}"/>')
    y += BAR + IHh + 26
    b.append(text(X, y, "Captura real con datos de ejemplo.", "g", 13, 400, INK3)); left_end = y
    # columna derecha
    r = dhead(b, RX, 72, RW, "STACK TÉCNICO")
    cats = [("IA Y LLMS", "OpenAI API · Anthropic (Claude) · Groq · Whisper · salida JSON validada · prompt engineering"),
            ("AUTOMATIZACIÓN", "n8n · webhooks · APIs REST · pg_cron · Edge Functions"),
            ("DATOS", "Supabase · PostgreSQL / SQL · RLS"),
            ("INTEGRACIONES", "Evolution API (WhatsApp) · Google APIs (OAuth) · Outlook · Postmark"),
            ("DESARROLLO", "TypeScript · Next.js · Git · GitHub · Python (básico)"),
            ("INFRAESTRUCTURA", "Docker · VPS · EasyPanel · GitHub Actions · Sentry · Resend"),
            ("DESARROLLO ASISTIDO POR IA", "Claude Code · Claude · ChatGPT")]
    for k, v in cats:
        b.append(text(RX, r, E(k), "g", 12.5, 600, CYAN_INK, 1.8)); r += 25
        for ln in wrap(v, "g", 17, 400, RW):
            b.append(text(RX, r, E(ln), "g", 17, 400, INK2)); r += 26
        r += 6; b.append(f'<rect x="{RX}" y="{r}" width="{RW}" height="1.5" fill="{RULE}"/>'); r += 30
    H = round(max(left_end, r) + 56)
    return svg(W, H, dossier_open(W, H) + "".join(b), "", "Proyectos construidos: GEOR, agente de IA para WhatsApp en producción, y GeorLuna, workspace con IA en beta privada. Stack técnico por categorías.")

def dossier_recorrido():
    W = 1240; X = 64; LW = 700; RX = 820; RW = 356; b = []
    b.append(text(X, 96, "No empecé automatizando procesos.", "b", 36, 700, INK, -0.6))
    b.append(text(X, 142, "Empecé trabajando dentro de ellos.", "b", 36, 700, CORAL_INK, -0.6))
    y = dhead(b, X, 214, LW, "EXPERIENCIA PROFESIONAL")
    jobs = [("AI Automation Engineer — GeorLabs", "proyecto propio", "2026 — Actualidad · Remoto · georlabs.com",
             ["Diseño, construyo, pruebo y despliego agentes y automatizaciones para pymes.",
              "Workflows en n8n con salida JSON validada en código, memoria persistente y derivación a una persona ante la duda.",
              "APIs REST y webhooks con control de acceso; despliegue en Docker y EasyPanel."]),
            ("Calidad y Operaciones — Sector industrial", "", "2020 — 2025 · País Vasco y Canarias",
             ["Inicio en logística y producción, también con almacenes automatizados.",
              "Control de calidad, trazabilidad y seguimiento de procesos productivos.",
              "Resolución de incidencias y acciones correctivas y preventivas.",
              "Coordinación operativa y formación de nuevas incorporaciones."])]
    for title, tag, meta, bullets in jobs:
        y += 4; b.append(text(X, y, E(title), "b", 25, 700, INK, -0.3))
        if tag: b.append(text(X + tw(title, "b", 25, 700, -0.3) + 10, y, E("· " + tag), "g", 16, 400, INK3))
        y += 28; b.append(text(X, y, E(meta), "g", 15.5, 400, INK3)); y += 32
        for bl in bullets:
            lines = wrap(bl, "g", 17, 400, LW - 24)
            b.append(f'<rect x="{X}" y="{y-9}" width="7" height="7" fill="{CYAN_INK}"/>')
            for i, ln in enumerate(lines): b.append(text(X + 22, y + i * 26, E(ln), "g", 17, 400, INK2))
            y += len(lines) * 26 + 6
        y += 26
    left_end = y - 26
    r = dhead(b, RX, 214, RW, "FORMACIÓN")
    for t, s1, s2 in (("AI Engineering Program", "4Geeks Academy", "2026 — Actualidad"), ("Transformación Digital y Agentes IA", "EADIC Canarias / EOI", "146 horas · 2026")):
        for i, ln in enumerate(wrap(t, "g", 17.5, 600, RW)): b.append(text(RX, r + i * 25, E(ln), "g", 17.5, 600, INK))
        r += len(wrap(t, "g", 17.5, 600, RW)) * 25
        b.append(text(RX, r, E(f"{s1} · {s2}"), "g", 15, 400, INK3)); r += 40
    r = dhead(b, RX, r + 10, RW, "IDIOMAS")
    b.append(text(RX, r, "Español · nativo", "g", 17, 400, INK2)); r += 50
    r = dhead(b, RX, r, RW, "CÓMO TRABAJO")
    l1 = wrap("Uso IA para acelerar el desarrollo.", "g", 17, 400, RW - 54)
    l2 = wrap("Yo diseño la arquitectura, integro, pruebo y valido lo que llega a producción.", "g", 17, 600, RW - 54)
    qh = 40 + (len(l1) + len(l2)) * 26
    b.append(f'<rect x="{RX}" y="{r-24}" width="{RW}" height="{qh}" fill="#ECEAE4"/><rect x="{RX}" y="{r-24}" width="6" height="{qh}" fill="{CORAL}"/>')
    yy = r + 4
    for ln in l1: b.append(text(RX + 28, yy, E(ln), "g", 17, 400, INK2)); yy += 26
    for ln in l2: b.append(text(RX + 28, yy, E(ln), "g", 17, 600, INK)); yy += 26
    r = r - 24 + qh
    H = round(max(left_end, r) + 60)
    return svg(W, H, dossier_open(W, H) + "".join(b), "", "Recorrido: AI Automation Engineer en GeorLabs (2026) y Calidad y Operaciones en el sector industrial (2020-2025). Formación: 4Geeks Academy y EADIC Canarias / EOI.")

# ---------- versiones móviles (720 px de diseño; GitHub las muestra a ~360) ----------
MW = 720; MX = 40; MCW = MW - 2 * MX

def mhead(b, y, label):
    lw = tw(label, "g", 21, 600, 4)
    b.append(text(MX, y, E(label), "g", 21, 600, INK, 4))
    if lw + 20 < MCW: b.append(f'<rect x="{MX+lw+18:.1f}" y="{y-8}" width="{MCW-lw-18:.1f}" height="2" fill="#C9C4B8"/>')
    return y + 62

def mlines(b, y, txt, fam, size, w8, col, lh, ls=0):
    for ln in wrap(txt, fam, size, w8, MCW):
        b.append(text(MX, y, E(ln), fam, size, w8, col, ls)); y += lh
    return y

def mproj(b, y, title, meta, em, rows):
    y = mlines(b, y + 8, title, "b", 44, 700, INK, 52, -0.6) + 2
    b.append(text(MX, y, E(em), "g", 25, 600, CORAL_INK)); y += 38
    b.append(text(MX, y, E(meta), "g", 25, 400, INK3)); y += 56
    for k, v in rows:
        b.append(text(MX, y, k, "g", 20, 600, CYAN_INK, 2.6)); y += 40
        y = mlines(b, y, v, "g", 28, 400, INK2, 41) + 22
    return y

def proyectos_movil():
    b = ['<defs><filter id="sh" x="-10%" y="-10%" width="120%" height="140%"><feDropShadow dx="0" dy="16" stdDeviation="16" flood-color="#0A1822" flood-opacity=".16"/></filter></defs>']
    y = mhead(b, 84, "PROYECTOS CONSTRUIDOS")
    y = mproj(b, y, "GEOR — Agente de IA para WhatsApp", "GeorLabs · código en GitHub", "En producción · v3 desde el 29/09/2026",
              [("QUÉ HACE", "Atiende el WhatsApp de un negocio: responde, detecta urgencias, avisa al equipo, recuerda citas y envía un reporte semanal."),
               ("ARQUITECTURA", "Webhook protegido → n8n → OpenAI (respuesta y acciones en JSON) → validación en código → envío."),
               ("PRUEBAS", "Fuga del prompt, clave falsa en el webhook, grupos y notas de voz.")])
    steps = [("WhatsApp", "mensaje o audio"), ("Webhook", "con clave"), ("n8n", "orquesta"), ("OpenAI", "JSON"), ("Validación", "en código"), ("Envío", "o aviso")]
    bh = 112; b.append(f'<rect x="{MX}" y="{y}" width="{MCW}" height="{bh*2}" rx="20" fill="#FFFFFF" stroke="{BD}"/>')
    cw = MCW / 3
    for i, (a, s) in enumerate(steps):
        r, c = divmod(i, 3); cx = MX + cw * c + cw / 2; yy = y + r * bh
        b.append(text(cx, yy + 52, E(a), "g", 25, 600, INK, 0, "middle")); b.append(text(cx, yy + 84, E(s), "g", 20, 400, INK3, 0, "middle"))
        if c: b.append(f'<path d="M{MX+cw*c-8:.1f} {yy+44} h14 m-6 -6 l6 6 l-6 6" fill="none" stroke="{CORAL}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(f'<rect x="{MX+24}" y="{y+bh}" width="{MCW-48}" height="1.5" fill="{BD}"/>')
    y += bh * 2 + 50
    y = mlines(b, y, "n8n · Evolution API · OpenAI · Whisper · Google Sheets · Webhooks · VPS", "g", 25, 600, CYAN_INK, 38) + 60
    y = mproj(b, y, "GeorLuna — Workspace con IA para autónomos", "Producto propio · georluna.com", "Beta privada desde septiembre de 2026",
              [("PRODUCTO", "Clientes, tareas, agenda, correo, propuestas y facturación."),
               ("IA", "Luna propone acciones en JSON; el servidor valida y la persona confirma."),
               ("DATOS", "Supabase y PostgreSQL: 139 migraciones SQL con seguridad por fila (RLS).")])
    ib64, (iw, ih) = webp_b64(PORT / "assets/img/georluna-hoy-3200.webp", 1280, 80)
    BAR = 46; IHh = MCW * ih / iw
    b.append(f'<g filter="url(#sh)"><rect x="{MX}" y="{y}" width="{MCW}" height="{BAR+IHh:.1f}" rx="16" fill="#FFFFFF"/></g>')
    b.append(f'<defs><clipPath id="scm"><rect x="{MX}" y="{y}" width="{MCW}" height="{BAR+IHh:.1f}" rx="16"/></clipPath></defs><g clip-path="url(#scm)">')
    b.append(f'<rect x="{MX}" y="{y}" width="{MCW}" height="{BAR}" fill="#EFEDE7"/>')
    for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")): b.append(f'<circle cx="{MX+24+i*21}" cy="{y+23}" r="7" fill="{c}"/>')
    b.append(f'<image x="{MX}" y="{y+BAR}" width="{MCW}" height="{IHh:.1f}" href="data:image/webp;base64,{ib64}"/></g>')
    y += BAR + IHh + 40
    b.append(text(MX, y, "Captura real con datos de ejemplo.", "g", 20, 400, INK3)); y += 90
    y = mhead(b, y, "STACK TÉCNICO")
    for k, v in [("IA Y LLMS", "OpenAI API · Anthropic (Claude) · Groq · Whisper · salida JSON validada · prompt engineering"),
                 ("AUTOMATIZACIÓN", "n8n · webhooks · APIs REST · pg_cron · Edge Functions"), ("DATOS", "Supabase · PostgreSQL / SQL · RLS"),
                 ("INTEGRACIONES", "Evolution API (WhatsApp) · Google APIs (OAuth) · Outlook · Postmark"),
                 ("DESARROLLO", "TypeScript · Next.js · Git · GitHub · Python (básico)"),
                 ("INFRAESTRUCTURA", "Docker · VPS · EasyPanel · GitHub Actions · Sentry · Resend"),
                 ("DESARROLLO ASISTIDO POR IA", "Claude Code · Claude · ChatGPT")]:
        b.append(text(MX, y, E(k), "g", 20, 600, CYAN_INK, 2.6)); y += 40
        y = mlines(b, y, v, "g", 28, 400, INK2, 41) + 4
        b.append(f'<rect x="{MX}" y="{y}" width="{MCW}" height="2" fill="{RULE}"/>'); y += 50
    H = round(y + 20)
    return svg(MW, H, dossier_open(MW, H) + "".join(b), "", "Proyectos construidos: GEOR y GeorLuna. Stack técnico.")

def recorrido_movil():
    b = []
    y = mlines(b, 96, "No empecé automatizando procesos.", "b", 50, 700, INK, 58, -0.8)
    y = mlines(b, y, "Empecé trabajando dentro de ellos.", "b", 50, 700, CORAL_INK, 58, -0.8) + 60
    y = mhead(b, y, "EXPERIENCIA PROFESIONAL")
    for title, meta, bullets in [("AI Automation Engineer — GeorLabs", "2026 — Actualidad · Remoto · proyecto propio",
                                  ["Diseño, construyo, pruebo y despliego agentes y automatizaciones para pymes.",
                                   "Workflows en n8n con salida JSON validada en código, memoria persistente y derivación a una persona ante la duda.",
                                   "APIs REST y webhooks con control de acceso; despliegue en Docker y EasyPanel."]),
                                 ("Calidad y Operaciones — Sector industrial", "2020 — 2025 · País Vasco y Canarias",
                                  ["Inicio en logística y producción, también con almacenes automatizados.",
                                   "Control de calidad, trazabilidad y seguimiento de procesos productivos.",
                                   "Resolución de incidencias y acciones correctivas y preventivas.",
                                   "Coordinación operativa y formación de nuevas incorporaciones."])]:
        y = mlines(b, y, title, "b", 36, 700, INK, 44, -0.4) + 2
        b.append(text(MX, y, E(meta), "g", 24, 400, INK3)); y += 52
        for bl in bullets:
            lines = wrap(bl, "g", 27, 400, MCW - 34)
            b.append(f'<rect x="{MX}" y="{y-14}" width="11" height="11" fill="{CYAN_INK}"/>')
            for i, ln in enumerate(lines): b.append(text(MX + 34, y + i * 40, E(ln), "g", 27, 400, INK2))
            y += len(lines) * 40 + 10
        y += 40
    y = mhead(b, y, "FORMACIÓN")
    for t, s in (("AI Engineering Program", "4Geeks Academy · 2026 — Actualidad"), ("Transformación Digital y Agentes IA", "EADIC Canarias / EOI · 146 horas · 2026")):
        y = mlines(b, y, t, "g", 28, 600, INK, 40)
        b.append(text(MX, y, E(s), "g", 24, 400, INK3)); y += 62
    y = mhead(b, y + 10, "IDIOMAS")
    b.append(text(MX, y, "Español · nativo", "g", 28, 400, INK2)); y += 80
    y = mhead(b, y, "CÓMO TRABAJO")
    l1 = wrap("Uso IA para acelerar el desarrollo.", "g", 28, 400, MCW - 80)
    l2 = wrap("Yo diseño la arquitectura, integro, pruebo y valido lo que llega a producción.", "g", 28, 600, MCW - 80)
    qh = 60 + (len(l1) + len(l2)) * 41
    b.append(f'<rect x="{MX}" y="{y-38}" width="{MCW}" height="{qh}" fill="#ECEAE4"/><rect x="{MX}" y="{y-38}" width="9" height="{qh}" fill="{CORAL}"/>')
    yy = y + 4
    for ln in l1: b.append(text(MX + 42, yy, E(ln), "g", 28, 400, INK2)); yy += 41
    for ln in l2: b.append(text(MX + 42, yy, E(ln), "g", 28, 600, INK)); yy += 41
    H = round(y - 38 + qh + 50)
    return svg(MW, H, dossier_open(MW, H) + "".join(b), "", "Recorrido, formación y forma de trabajar de Noelia Soto Vega.")

def contacto_movil():
    b = []; body = []
    body.append(text(MX, 80, "CONTACTO", "g", 20, 600, CYAN, 2.6))
    y = 146
    for ln in ["Si tu equipo necesita", "que la IA haga cosas", "—no solo que las diga—,"]:
        body.append(text(MX, y, E(ln), "b", 50, 700, FG, -0.8)); y += 60
    body.append(text(MX, y, "hablemos.", "b", 50, 700, CORAL, -0.8)); y += 64
    body.append(text(MX, y, "Las Palmas de Gran Canaria · Remoto / Híbrido", "g", 23, 400, FG3)); y += 70
    for k, n, c, t in (("icon", "mail", CORAL, "noeliasotovega95@gmail.com"), ("in", None, FG, "in/noeliasotovega"), ("icon", "globe", CYAN, "noeliasotovega.tech")):
        body.append(linkedin(MX, y - 26, 30, FG) if k == "in" else icon(n, MX, y - 26, 30, c, 2))
        body.append(text(MX + 48, y, E(t), "g", 27, 500, FG2)); y += 56
    H = round(y + 30)
    b.append(f'<defs><radialGradient id="cgl" cx="1" cy="1" r=".9"><stop offset="0" stop-color="{CORAL}" stop-opacity=".2"/><stop offset="1" stop-color="{CORAL}" stop-opacity="0"/></radialGradient></defs>')
    b.append(card_open(MW, H)); b.append(f'<rect x="1" y="1" width="{MW-2}" height="{H-2}" rx="22" fill="url(#cgl)"/>')
    return svg(MW, H, "".join(b + body), "", "Contacto: noeliasotovega95@gmail.com · in/noeliasotovega · noeliasotovega.tech")


files = {"portada.svg": hero_chat(), "portada-movil.svg": hero_chat_movil(), "proyectos.svg": dossier_proyectos(), "proyectos-movil.svg": proyectos_movil(),
         "recorrido.svg": dossier_recorrido(), "recorrido-movil.svg": recorrido_movil(), "contacto.svg": contacto(), "contacto-movil.svg": contacto_movil()}
for k in ("btn-portfolio", "btn-cv", "btn-linkedin", "btn-email", "btn-codigo", "btn-demo", "btn-georluna", "btn-caso", "btn-escribeme"):
    files[k + ".svg"] = button(*BTNS[k])
for k, v in files.items():
    (OUT / k).write_text(v, encoding="utf-8")
    print(f"{k:24} {len(v.encode())//1024:5d} KB")
