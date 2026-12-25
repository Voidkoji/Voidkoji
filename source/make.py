"""Draws the moving pictures of the profile from profile.json: the demo screens, the skills panel and the buttons.

    pip install fonttools brotli
    python source/make.py

GitHub runs this by itself whenever a file in this folder changes.
"""
import base64, io, json, re, sys
from pathlib import Path
from fontTools import subset
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
MONO = HERE / "fonts" / "jetbrains-mono-bold.woff2"      # screens and small labels
DISPLAY = HERE / "fonts" / "reggae-one.woff2"            # name, skills, buttons
INK = {"white": "#fff", "grey": "#bdbdbd", "dim": "#7a7a7a", "red": "#ff3b5c"}
FALLBACK = "J,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def stop(message):
    sys.exit("\nprofile.json needs a small fix: " + message + "\n")


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def save(name, svg):
    path = OUT / name
    if path.exists() and path.read_text("utf-8") == svg:
        return
    path.write_text(svg, "utf-8", newline="\n")
    print("drew", name)


def describe(picture, about):
    """The words that screen readers and search engines get for a picture. They sit in the main README.md, and this keeps them in step with the picture."""
    readme = HERE.parent / "README.md"; old = readme.read_text("utf-8")
    new = re.sub(rf'(<img [^>]*src="assets/{re.escape(picture)}"[^>]*alt=")[^"]*', lambda m: m[1] + esc(about), old)
    if new != old: readme.write_text(new, "utf-8", newline="\n"); print("described", picture, "in README.md")


def outline(font, text, size, x, y):
    """Text as a shape, so it looks the same on every device. Returns the shape and where it ends."""
    f = TTFont(font); glyphs = f.getGlyphSet(); letters = f.getBestCmap(); k = size / f["head"].unitsPerEm; shape = ""
    for c in text:
        if ord(c) not in letters:
            stop(f'the letter "{c}" in "{text}" is not in the font. Use plain English letters, numbers and signs.')
        pen = SVGPathPen(glyphs, lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        glyphs[letters[ord(c)]].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        shape += pen.getCommands(); x += glyphs[letters[ord(c)]].width * k
    return shape, x


def small_font(text):
    """Only the letters that are used, packed into the picture."""
    f = TTFont(MONO, recalcTimestamp=False); o = subset.Options(); o.flavor = "woff2"; o.layout_features = []; o.hinting = False; o.name_IDs = []; o.notdef_outline = False
    missing = [c for c in sorted(set(text)) if ord(c) not in f.getBestCmap()]
    if missing:
        stop(f'the sign "{missing[0]}" is not in the font used for screens.')
    s = subset.Subsetter(o); s.populate(text="".join(sorted(set(text)))); s.subset(f); f.flavor = "woff2"; b = io.BytesIO(); f.save(b)
    return base64.b64encode(b.getvalue()).decode()


# ---------------------------------------------------------------- demo screens

def pieces(line):
    """'<white>text', 'question: [typed answer]' -> [(text, colour, typed)]"""
    ink, out = None, []
    for m in re.finditer(r"<(white|grey|dim|red)>|\[([^\]]+)\]|.", line):
        if m[1]: ink = m[1]
        elif m[2]: out.append((m[2], ink or "red", True))
        elif out and not out[-1][2] and out[-1][1] == (ink or "grey"): out[-1] = (out[-1][0] + m[0], out[-1][1], False)
        else: out.append((m[0], ink or "grey", False))
    return out


def screen(name, about, lines, size=21, left=26):
    if not 1 <= len(lines) <= 11:
        stop(f'screen "{name}" has {len(lines)} lines. It can hold 1 to 11.')
    adv = size * .6; step = min(38, 288 / max(1, len(lines) - 1)); top = (360 - step * (len(lines) - 1)) / 2 + 7
    # when does each line appear?
    t, plan = .05, []
    for line in lines:
        parts = pieces(line); length = sum(len(p[0]) for p in parts)
        if length > 47:
            stop(f'this line in screen "{name}" has {length} letters, and 47 fit: {line}')
        plan.append((t, parts)); t += sum(len(p[0]) for p in parts if p[2]) * .055 + (.45 if parts else 0)
    loop = round(t + 5.2, 2); css, body = [], []; hold = "97.5%"; pc = lambda s, later=0: f"{s / loop * 100 + later:.2f}%"      # later: the next step, so a line switches on at once instead of fading in
    slide = lambda v: f"transform:translateX({v:.1f}px)"
    for n, (at, parts) in enumerate(plan):
        x, y = left, top + n * step
        for text, ink, typed in parts:
            k = len(body); w = len(text) * adv; label = f'class="{ink}" textLength="{w:.1f}">{esc(text)}</text>'
            if typed:      # a window slides open over the words, one letter at a time
                end = at + len(text) * .055
                for tag, off in (("o", -w), ("i", w)):
                    css.append(f"@keyframes {tag}{k}{{0%,{pc(at)}{{{slide(off)};animation-timing-function:steps({len(text)})}}{pc(end)},{hold}{{{slide(0)};animation-timing-function:step-end}}98%,100%{{{slide(off)}}}}}")
                body.append(f'<g class="k" style="animation-name:o{k}"><svg x="{x:.1f}" y="{y - size:.1f}" width="{w:.1f}" height="{size * 1.5:.0f}" overflow="hidden"><g class="k" style="animation-name:i{k}"><text x="0" y="{size}" {label}</g></svg></g>')
                at = end
            else:
                css.append(f"@keyframes k{k}{{0%,{pc(at)}{{opacity:0}}{pc(at, .01)},{hold}{{opacity:1}}98%,100%{{opacity:0}}}}")
                body.append(f'<g class="k" style="animation-name:k{k}"><text x="{x:.1f}" y="{y:.1f}" {label}</g>')
            x += w
    # a waiting cursor after the last word
    css.append(f"@keyframes e{{0%,{pc(t)}{{opacity:0}}{pc(t, .01)},{hold}{{opacity:1}}98%,100%{{opacity:0}}}}@keyframes q{{50%{{opacity:0}}}}.q{{animation:q 1.06s step-end infinite}}")
    body.append(f'<g class="k" style="animation-name:e"><rect class="q" x="{x + 5:.1f}" y="{y - size * .8:.1f}" width="{adv:.1f}" height="{size}" fill="{INK["red"]}"/></g>')
    # the loop opens on the finished screen, so it is never empty when it comes into view. 36 clear pixels below are the gap to the next project.
    save(f"{name}.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 396" width="640" height="396" role="img" aria-label="{esc(about)}"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset=".35" stop-color="#0d0d0d"/><stop offset="1" stop-color="#3d0000"/></linearGradient></defs>'
         f'<style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{small_font("".join(p[0] for _, q in plan for p in q))}) format("woff2")}}text{{font:700 {size}px {FALLBACK};white-space:pre}}' + "".join(f".{n}{{fill:{c}}}" for n, c in INK.items()) +
         f'.k{{animation:{loop}s linear -{loop * .975 - 2.6:.2f}s infinite both}}{"".join(css)}@media (prefers-reduced-motion:reduce){{.k{{animation-play-state:paused}}.q{{animation:none}}}}</style>'
         f'<rect width="640" height="360" rx="10" fill="url(#g)"/>{"".join(body)}<rect x="1" y="1" width="638" height="358" rx="9" fill="none" stroke="#8b0000" stroke-width="2"/></svg>\n')


# ---------------------------------------------------------------- skills panel

def wrap(words, size, gap, left, right):
    """Fills each row, and lets a shorter word move up into a space that is left."""
    todo, rows = list(words), []
    while todo:
        x, row = left, []
        for w in list(todo):
            end = outline(DISPLAY, w, size, x, 0)[1]
            if end <= right: row.append((w, x)); x = end + gap; todo.remove(w)
        rows.append(row)
    return rows


def fits(words, size, room):
    """The size asked for, or smaller if the longest word would not fit."""
    for w in words:
        size = min(size, int(size * room / outline(DISPLAY, w, size, 0, 0)[1]))
    if size < 32: stop(f'"{max(words, key=len)}" is too long for the skills panel.')
    return size


def panel(name, sharp, soft, phone):
    W, left, right = (640, 40, 620) if phone else (1280, 52, 1066)
    big, small = fits(sharp, 78, right - left), fits(soft, 55, right - left); labels, top, low = [], [], []; y = 130 if phone else 118
    if phone: labels.append(("in focus", left, 48, "#fff"))
    else: labels.append(("in focus", 1096, 114, "#fff"))
    for row in wrap(sharp, big, 40 if phone else 58, left, right):
        top += [(w, x, y) for w, x in row]; y += 86
    y -= 86
    if soft:
        if phone: labels.append(("coming into focus", left, y + 58, "#ff8095")); y += 130
        else: labels += [("coming into", 1096, y + 88, "#ff8095"), ("focus", 1096, y + 116, "#ff8095")]; y += 104
        for row in wrap(soft, small, 48 if phone else 56, left, right):
            low += [(w, x, y) for w, x in row]; y += 78
        y -= 78
    H = y + (44 if phone else 40); N = len(low); loop = round(N * 1.8, 1) or 1; css = art = ""
    for n, (word, x, y) in enumerate(low):      # an autofocus box visits each word, and it turns sharp
        shape, end = outline(DISPLAY, word, small, x, y); a, w = n / N * 100, 100 / N; on, off = a + w * .28, a + w * .92; z = min(100, a + w * 1.12) if n < N - 1 else 100
        css += (f"@keyframes s{n}{{0%,{a + w * .12:.2f}%{{opacity:0}}{on:.2f}%,{off:.2f}%{{opacity:1}}{z:.2f}%,100%{{opacity:0}}}}"
                f"@keyframes u{n}{{0%,{a + w * .12:.2f}%{{opacity:.8}}{on:.2f}%,{off:.2f}%{{opacity:0}}{z:.2f}%,100%{{opacity:.8}}}}"
                f"@keyframes b{n}{{0%,{max(0, a - .01):.2f}%{{opacity:0;transform:scale(1.14)}}{a:.2f}%{{opacity:1;transform:scale(1.14)}}{a + w * .18:.2f}%,{off:.2f}%{{opacity:1;transform:scale(1)}}{off + .01:.2f}%,100%{{opacity:0;transform:scale(1)}}}}")
        x1, x2, y1, y2, q = x - 16, end + 14, y - 56, y + 17, 16
        art += (f'<path d="{shape}" fill="#c9c9c9" filter="url(#z)" class="k u" style="animation-name:u{n}"/><path d="{shape}" fill="#fff" class="k" style="animation-name:s{n}"/>'
                f'<path class="k" style="animation-name:b{n};transform-origin:{(x1 + x2) / 2:.0f}px {(y1 + y2) / 2:.0f}px" d="M{x1:.0f} {y1 + q}V{y1}h{q}M{x2 - q:.0f} {y1}h{q}v{q}M{x2:.0f} {y2 - q}v{q}h-{q}M{x1 + q:.0f} {y2}h-{q}v-{q}" fill="none" stroke="#dc143c" stroke-width="4"/>')
    about = "In focus: " + ", ".join(sharp) + "." + (" Coming into focus: " + ", ".join(soft) + "." if soft else "")
    save(name, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(about)}"><defs><linearGradient id="g"><stop offset="0" stop-color="#0d0d0d"/><stop offset=".55" stop-color="#1a0204"/><stop offset="1" stop-color="#5a0008"/></linearGradient><filter id="z" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="5"/></filter></defs>'
         f'<style>.k{{animation:{loop}s ease-in-out infinite both}}{css}@media (prefers-reduced-motion:reduce){{.k{{animation:none;opacity:0}}.u{{opacity:.8}}}}</style><rect width="{W}" height="{H}" rx="10" fill="url(#g)"/>'
         + "".join(f'<path d="{outline(DISPLAY, w, big, x, y)[0]}" fill="#fff"/>' for w, x, y in top) + art + "".join(f'<path d="{outline(MONO, t, 24 if phone else 20, x, y)[0]}" fill="{c}"/>' for t, x, y, c in labels) + "</svg>\n")
    return about


# ---------------------------------------------------------------- buttons

def button(name, text, main):
    shape, end = outline(DISPLAY, text, 34, 0, 0); w = int(end) + 64
    save(f"btn-{name}.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 68" width="{w}" height="68" role="img" aria-label="{esc(text)}"><rect x="2" y="2" width="{w - 4}" height="64" rx="9" fill="{"#dc143c" if main else "#0d0d0d"}" stroke="{"#dc143c" if main else "#8b0000"}" stroke-width="3"/><path transform="translate(32 46)" d="{shape}" fill="#fff"/></svg>\n')


if __name__ == "__main__":
    try:
        me = json.loads((HERE / "profile.json").read_text("utf-8"))
    except json.JSONDecodeError as e:
        stop(f"line {e.lineno} could not be read. A comma or a quote mark is probably missing there or on the line before.")
    for name, s in me["screens"].items():
        if not re.fullmatch(r"[a-z0-9-]+", name): stop(f'call the screen "{name}" something with only small letters, numbers and dashes.')
        screen(name, s["about"], s["lines"]); describe(f"{name}.svg", s["about"])
    describe("focus.svg", panel("focus.svg", me["in focus"], me["coming into focus"], False)); panel("focus-phone.svg", me["in focus"], me["coming into focus"], True)
    for b in (("portfolio", "Portfolio", True), ("email", "Email me", False), ("linkedin", "LinkedIn", False), ("instagram", "Instagram", False)): button(*b)
