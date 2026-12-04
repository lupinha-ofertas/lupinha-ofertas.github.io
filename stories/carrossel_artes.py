"""Artes do carrossel do FEED (1080x1350): capa, 1 slide por produto e slide final "QUER O LINK?".
Estilos "clean" (o das capinhas da Ari: capa com foto, slides off-white, final QUER O LINK?) e "xadrez" (lilás).
Veio da branch rotina-diaria do robo-ofertas (rotina/feed_artes.py), sem mudar o desenho.
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat

AQUI = os.path.dirname(os.path.abspath(__file__))
FONTES = os.path.join(AQUI, "assets", "fontes")
W, H = 1080, 1350
CREME, LIL1, LIL2 = (250, 246, 238), (234, 223, 243), (216, 200, 233)
ROSA, ROXO, AMARELO, MENTA, ROXO_ESC = (228, 106, 158), (111, 76, 165), (241, 199, 66), (190, 229, 214), (64, 52, 92)


def fonte(nome, tam):
    if nome.startswith("Lora"):
        arq, peso = ("Lora-Italic-Variable.ttf" if "Italic" in nome else "Lora-Variable.ttf"), nome.split("-")[-1]
        f = ImageFont.truetype(os.path.join(FONTES, arq), tam)
        try:
            f.set_variation_by_name(peso if peso in ("Regular", "Medium", "SemiBold", "Bold") else "Bold")
        except Exception:
            pass
        return f
    return ImageFont.truetype(os.path.join(FONTES, f"Poppins-{nome}.ttf"), tam)


def reais(v):
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def sujeira(foto):
    """Quanto a foto é "poluída": muita borda/escrita e fundo irregular. Menor = mais limpa (boa pra capa)."""
    if foto is None:
        return 9.0
    g = foto.convert("L").resize((256, 256))
    e = g.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0)
    frac = ImageStat.Stat(e).mean[0] / 255
    borda = Image.new("L", (256, 256), 0); ImageDraw.Draw(borda).rectangle((6, 6, 249, 249), fill=255)
    borda = ImageOps.invert(borda)
    desvio = ImageStat.Stat(g, borda).stddev[0] / 255
    return frac + desvio


def limpas(fotos, k=3):
    """As k fotos mais limpas (sem repetir), na ordem da mais limpa pra menos."""
    ok = [f for f in fotos if f is not None]
    return sorted(ok, key=sujeira)[:k]


def colagem(im, fotos, cx, cy, grande, lado, dx, r=40):
    """Capa: 1 foto grande no meio e 2 menores inclinadas atrás (cartões brancos com sombra)."""
    def card(foto, w, ang):
        pad = max(10, w // 28)
        c = Image.new("RGBA", (w, w), (0, 0, 0, 0))
        ImageDraw.Draw(c).rounded_rectangle((0, 0, w - 1, w - 1), r, fill=(255, 255, 255, 255))
        t = ImageOps.fit(foto.convert("RGB"), (w - 2 * pad, w - 2 * pad), centering=(0.5, 0.5))
        m = Image.new("L", t.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, t.size[0] - 1, t.size[1] - 1), r - pad // 2, fill=255)
        c.paste(t, (pad, pad), m)
        sh = Image.new("RGBA", (w + 120, w + 120), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((60, 75, w + 60, w + 75), r, fill=(80, 60, 90, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(24))
        sh.paste(c, (60, 60), c)
        return sh.rotate(ang, resample=Image.BICUBIC, expand=True)
    fs = list(fotos)
    if not fs:
        return
    principal, lados = fs[0], fs[1:3]
    for k, f in enumerate(lados):
        c = card(f, lado, 8 if k == 0 else -8)
        x = cx - dx if k == 0 else cx + dx
        im.paste(c, (int(x - c.width / 2), int(cy - c.height / 2 + 30)), c)
    c = card(principal, grande, 0)
    im.paste(c, (int(cx - c.width / 2), int(cy - c.height / 2)), c)


def xadrez():
    im = Image.new("RGB", (W, H), CREME)
    d = ImageDraw.Draw(im)
    c = 100
    for i in range(W // c + 1):
        for j in range(H // c + 1):
            a, b = i % 2, j % 2
            if a or b:
                d.rectangle((i * c, j * c, i * c + c - 1, j * c + c - 1), fill=LIL2 if (a and b) else LIL1)
    return im


def estrela(d, x, y, r, cor, rot=0):
    pts = []
    for k in range(10):
        ang = math.radians(rot - 90 + k * 36)
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((x + rr * math.cos(ang), y + rr * math.sin(ang)))
    d.polygon(pts, fill=cor)


def estrelas(d, cores=(AMARELO, ROSA)):
    for x, y, r, c, rot in ((110, 420, 36, 0, 8), (970, 470, 34, 0, -10), (120, 860, 24, 1, 12),
                            (960, 900, 26, 1, -6), (150, 1150, 30, 0, 10), (940, 1180, 26, 0, -14)):
        estrela(d, x, y, r, cores[c % len(cores)], rot)


def centro(d, y, t, f, cor, **kw):
    d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=cor, **kw)


def quebra(d, t, f, larg, maxl=2):
    linhas, l = [], ""
    for p in t.split():
        if d.textlength((l + " " + p).strip(), font=f) <= larg:
            l = (l + " " + p).strip()
        else:
            linhas.append(l); l = p
    linhas.append(l)
    if len(linhas) > maxl:
        linhas = linhas[:maxl]
        while d.textlength(linhas[-1] + "…", font=f) > larg and " " in linhas[-1]:
            linhas[-1] = linhas[-1].rsplit(" ", 1)[0]
        linhas[-1] += "…"
    return linhas


def polaroid(im, foto, cx, cy, w, h, ang=-2):
    """foto com borda branca grossa, cantos redondos, levemente torta e com sombra (igual à referência)"""
    b, r = 22, 46
    card = Image.new("RGBA", (w + 2 * b, h + 2 * b), (0, 0, 0, 0))
    m = Image.new("L", card.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, card.width - 1, card.height - 1), r + b, fill=255)
    card.paste((255, 255, 255, 255), (0, 0), m)
    if foto is not None:
        f = ImageOps.fit(foto.convert("RGB"), (w, h), centering=(0.5, 0.45))
    else:
        f = Image.new("RGB", (w, h), (240, 236, 245))
    mf = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mf).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    card.paste(f, (b, b), mf)
    card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
    sombra = Image.new("RGBA", card.size, (0, 0, 0, 0))
    sombra.paste((90, 60, 120, 70), (0, 0), card.split()[3])
    sombra = sombra.filter(ImageFilter.GaussianBlur(18))
    x, y = cx - card.width // 2, cy - card.height // 2
    im.paste(sombra, (x + 6, y + 16), sombra)
    im.paste(card, (x, y), card)


def pilula(d, y, t, f, fundo, cor, padx=36, pady=16, cx=W // 2):
    tw = d.textlength(t, font=f)
    a = f.getbbox("Ag")
    hgt = a[3] - a[1]
    x0, x1 = cx - tw / 2 - padx, cx + tw / 2 + padx
    d.rounded_rectangle((x0, y, x1, y + hgt + 2 * pady), (hgt + 2 * pady) // 2, fill=fundo)
    d.text((cx - tw / 2, y + pady - a[1]), t, font=f, fill=cor)
    return y + hgt + 2 * pady


def rodape(d, k, n, cor=ROXO):
    f = fonte("Medium", 30)
    d.text((60, H - 72), "@lupinhadaari", font=f, fill=cor)
    t = f"{k}/{n}"
    d.text((W - 60 - d.textlength(t, font=f), H - 72), t, font=f, fill=cor)


def titulo(d, y, texto, tam=112, maxl=2, larg=960):
    f = fonte("Lora-Bold", tam)
    while True:
        ls = quebra(d, texto, f, larg, 9)
        if len(ls) <= maxl or tam <= 64:
            break
        tam -= 8; f = fonte("Lora-Bold", tam)
    for l in quebra(d, texto, f, larg, maxl):
        centro(d, y, l, f, ROSA, stroke_width=5, stroke_fill=CREME)
        y += int(tam * 1.0)
    return y


def gerar(itens, fotos, out, tema="Achados do dia", kw="EU QUERO", limite=18, estilo="xadrez"):
    os.makedirs(out, exist_ok=True)
    for velho in os.listdir(out):
        if velho.endswith(".png"):
            os.remove(os.path.join(out, velho))
    pares = list(zip(itens, fotos))[:limite]
    n = len(pares) + 2
    forte = lambda i: bool(i.get("de")) and (i.get("off") or 0) >= 30

    hero = next(iter(limpas([f for _, f in pares], 1)), None)
    if estilo == "clean":
        clean(pares, hero, out, tema, n, forte)
        final(hero, out, kw, n)
        return n

    # capa
    im = xadrez(); d = ImageDraw.Draw(im)
    estrelas(d)
    y = titulo(d, 70, tema, 112, 2)
    polaroid(im, hero, W // 2, y + 380, 540, 640, -2)
    d = ImageDraw.Draw(im)
    menor = min(i["por"] for i, _ in pares if i.get("por")) if any(i.get("por") for i, _ in pares) else 0
    offs = [i["off"] for i, _ in pares if forte(i)]
    sub = f"{len(pares)} achados " + (f"com até {max(offs)}% OFF" if offs else (f"a partir de {reais(menor)}" if menor else "pra você"))
    yp = pilula(d, H - 270, sub, fonte("Medium", 42), ROXO, CREME, 40, 18)
    pilula(d, yp + 16, "arrasta pro lado »", fonte("Medium", 34), CREME, ROXO, 30, 10)
    rodape(d, 1, n)
    im.save(os.path.join(out, "F00-capa.png"))

    # produtos
    for k, (i, f) in enumerate(pares, 2):
        im = xadrez(); d = ImageDraw.Draw(im)
        estrelas(d)
        centro(d, 52, f"achado nº {k - 1}", fonte("Lora-Italic-SemiBold", 52), ROSA, stroke_width=4, stroke_fill=CREME)
        polaroid(im, f, W // 2, 520, 640, 700, -2 if k % 2 else 2)
        d = ImageDraw.Draw(im)
        if forte(i):  # selo redondo de desconto no canto da foto
            cx, cy, r = 820, 190, 92
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ROSA, outline=CREME, width=8)
            fb, fo = fonte("Bold", 54), fonte("Bold", 28)
            t = f"-{i['off']}%"
            d.text((cx - d.textlength(t, font=fb) / 2, cy - 52), t, font=fb, fill=CREME)
            d.text((cx - d.textlength("OFF", font=fo) / 2, cy + 10), "OFF", font=fo, fill=CREME)
        fn = fonte("Medium", 38)
        y = 930
        for l in quebra(d, i["nome"], fn, 900, 2):
            y = pilula(d, y, l, fn, ROXO, CREME, 34, 10) + 8
        if forte(i):
            fd = fonte("Lora-Italic-Medium", 40)
            de = f"de {reais(i['de'])}"
            tw = d.textlength(de, font=fd)
            d.text(((W - tw) / 2, y + 10), de, font=fd, fill=ROXO_ESC)
            d.line(((W - tw) / 2 + d.textlength("de ", font=fd), y + 38, (W + tw) / 2, y + 38), fill=ROXO_ESC, width=3)
        else:
            centro(d, y + 10, "preço de achadinho", fonte("Lora-Italic-Medium", 40), ROXO_ESC)
        if i.get("por"):
            centro(d, y + 58, ("por " if forte(i) else "") + reais(i["por"]), fonte("Lora-Bold", 96), ROSA, stroke_width=5, stroke_fill=CREME)
        else:
            centro(d, y + 70, "confere o preço no link", fonte("Lora-Bold", 60), ROSA, stroke_width=4, stroke_fill=CREME)
        rodape(d, k, n)
        im.save(os.path.join(out, f"F{k - 1:02d}.png"))

    final(hero, out, kw, n)
    return n


def final(hero, out, kw, n):
    """foto escurecida + QUER O LINK? COMENTA "KW" (igual à referência)"""
    if hero is not None:
        im = Image.blend(ImageOps.fit(hero.convert("RGB"), (W, H)).filter(ImageFilter.GaussianBlur(10)),
                         Image.new("RGB", (W, H), (58, 46, 62)), 0.62)
    else:
        im = Image.new("RGB", (W, H), (58, 46, 62))
    d = ImageDraw.Draw(im)
    for x, y, r, c, rot in ((130, 300, 32, (190, 210, 240), 0), (960, 320, 36, (250, 226, 150), 10), (110, 640, 30, (240, 190, 215), -8),
                            (980, 640, 28, (255, 255, 255), 6), (170, 900, 28, (250, 226, 150), 4), (920, 900, 26, MENTA, -10)):
        estrela(d, x, y, r, c, rot)
    fb = fonte("Bold", 104)
    t = "QUER O LINK?"
    tw = d.textlength(t, font=fb)
    centro(d, 330, t, fb, CREME)
    d.line(((W - tw) / 2, 462, (W + tw) / 2, 462), fill=CREME, width=6)
    centro(d, 480, "COMENTA", fb, CREME)
    fk = fonte("Bold", 104 if len(kw) <= 9 else 84)
    t = f"“{kw}”"
    tw = d.textlength(t, font=fk)
    centro(d, 630, t, fk, CREME)
    d.ellipse(((W - tw) / 2 - 40, 615, (W + tw) / 2 + 40, 775), outline=MENTA, width=6)
    centro(d, 800, "que eu te mando no direct", fonte("Medium", 48), CREME)
    pilula(d, 1080, "ou toca no link da bio", fonte("Medium", 44), MENTA, ROXO_ESC, 40, 16)
    rodape(d, n, n, CREME)
    im.save(os.path.join(out, f"F{n - 1:02d}-final.png"))


OFF, TINTA, CINZA = (250, 247, 243), (58, 46, 62), (150, 140, 150)


def foto_cheia(foto, w, h, escuro=0.0):
    base = ImageOps.fit(foto.convert("RGB"), (w, h), centering=(0.5, 0.45)) if foto is not None else Image.new("RGB", (w, h), (236, 230, 240))
    return Image.blend(base, Image.new("RGB", (w, h), (30, 24, 34)), escuro) if escuro else base


def cartao(im, foto, box, r=44):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    sh = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 50, w + 40, h + 50), r, fill=(80, 60, 90, 45))
    sh = sh.filter(ImageFilter.GaussianBlur(20))
    im.paste(sh, (x0 - 40, y0 - 40), sh)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    im.paste(foto_cheia(foto, w, h), (x0, y0), m)


def brilhos(d, pts, cor=(255, 255, 255)):
    for x, y, r in pts:
        d.line((x - r, y, x + r, y), fill=cor, width=3); d.line((x, y - r, x, y + r), fill=cor, width=3)
        q = r * 0.6
        d.line((x - q, y - q, x + q, y + q), fill=cor, width=2); d.line((x - q, y + q, x + q, y - q), fill=cor, width=2)


def clean(pares, hero, out, tema, n, forte):
    # capa: foto cheia escurecida, título em itálico + loja em maiúsculas, pílula rosa (igual à capa das capinhas)
    im = foto_cheia(hero, W, H, 0.45); d = ImageDraw.Draw(im)
    linha1, _, loja = tema.partition("|")
    tam = 130; f = fonte("Lora-Italic-Regular", tam)
    while len(quebra(d, linha1, f, 960, 9)) > 2 and tam > 80:
        tam -= 10; f = fonte("Lora-Italic-Regular", tam)
    linhas = quebra(d, linha1, f, 960, 2)
    y = 760 - int(tam * 1.05) * len(linhas) - (int(tam * 1.05) if loja else 0)
    for l in linhas:
        centro(d, y, l, f, (255, 255, 255)); y += int(tam * 1.05)
    if loja:  # "na SHOPEE": "na" em itálico, loja em maiúsculas
        fi, fr = f, fonte("Lora-Regular", tam)
        a1, a2 = loja.split(" ", 1) if " " in loja else ("", loja)
        w1, w2 = d.textlength(a1 + " ", font=fi), d.textlength(a2.upper(), font=fr)
        x = (W - w1 - w2) / 2
        d.text((x, y), a1 + " ", font=fi, fill=(255, 255, 255)); d.text((x + w1, y), a2.upper(), font=fr, fill=(255, 255, 255))
        y += int(tam * 1.05)
    menor = min((i["por"] for i, _ in pares if i.get("por")), default=0)
    offs = [i["off"] for i, _ in pares if forte(i)]
    sub = f"{len(pares)} achados " + (f"até {max(offs)}% OFF" if offs else (f"a partir de {reais(menor)}" if menor else ""))
    yp = pilula(d, y + 20, sub.strip(), fonte("Regular", 42), (247, 200, 222), TINTA, 40, 14)
    centro(d, yp + 34, "arrasta pro lado  »", fonte("Medium", 36), (255, 255, 255))
    brilhos(d, ((150, 260, 34), (210, 330, 16), (930, 1020, 30), (870, 1080, 16)))
    rodape(d, 1, n, (255, 255, 255))
    im.save(os.path.join(out, "F00-capa.png"))

    # produtos: fundo liso, foto grande, nome em serifa, preço rosa
    for k, (i, f) in enumerate(pares, 2):
        im = Image.new("RGB", (W, H), OFF); d = ImageDraw.Draw(im)
        cartao(im, f, (70, 70, W - 70, 900))
        d = ImageDraw.Draw(im)
        pilula(d, 100, f"nº {k - 1}", fonte("Medium", 30), (255, 255, 255), TINTA, 22, 8, cx=150)
        if forte(i):
            t = f"-{i['off']}% OFF"; ft = fonte("Bold", 34)
            pilula(d, 100, t, ft, ROSA, (255, 255, 255), 24, 10, cx=W - 100 - d.textlength(t, font=ft) / 2 - 24)
        fn = fonte("Lora-SemiBold", 46); y = 950
        for l in quebra(d, i["nome"], fn, 900, 2):
            centro(d, y, l, fn, TINTA); y += 58
        y += 10
        if forte(i):
            fd = fonte("Lora-Italic-Regular", 38); de = f"de {reais(i['de'])}"
            tw = d.textlength(de, font=fd)
            d.text(((W - tw) / 2, y), de, font=fd, fill=CINZA)
            d.line(((W - tw) / 2 + d.textlength("de ", font=fd), y + 27, (W + tw) / 2, y + 27), fill=CINZA, width=2)
        else:
            centro(d, y, "preço de achadinho", fonte("Lora-Italic-Regular", 38), CINZA)
        if i.get("por"):
            centro(d, y + 46, reais(i["por"]), fonte("Lora-Bold", 92), ROSA)
        else:
            centro(d, y + 56, "confere o preço no link", fonte("Lora-Bold", 56), ROSA)
        rodape(d, k, n, CINZA)
        im.save(os.path.join(out, f"F{k - 1:02d}.png"))


def tiktok(itens, fotos, out, tema="Achados do dia", limite=30):
    """Fotos do TikTok (1080x1920), SEM preço e sem chamar pra link externo.
    Texto longe das áreas que a interface do TikTok cobre (topo, lateral direita e rodapé)."""
    global W, H
    W0, H0 = W, H
    W, H = 1080, 1920
    try:
        os.makedirs(out, exist_ok=True)
        for velho in os.listdir(out):
            if velho.endswith(".png"):
                os.remove(os.path.join(out, velho))
        pares = list(zip(itens, fotos))[:limite]
        hero = next(iter(limpas([f for _, f in pares], 1)), None)
        n = len(pares) + 2
        # capa: fundo liso + colagem das fotos mais limpas (texto longe da interface do TikTok)
        im = Image.new("RGB", (W, H), OFF); d = ImageDraw.Draw(im)
        tam = 120; f = fonte("Lora-Italic-Bold", tam)
        while len(quebra(d, tema, f, 860, 9)) > 2 and tam > 72:
            tam -= 8; f = fonte("Lora-Italic-Bold", tam)
        y = 300
        for l in quebra(d, tema, f, 860, 2):
            d.text((80 + (860 - d.textlength(l, font=f)) / 2, y), l, font=f, fill=TINTA); y += int(tam * 1.05)
        colagem(im, limpas([f for _, f in pares], 3), 510, y + 440, 620, 360, 260)
        d = ImageDraw.Draw(im)
        yp = pilula(d, y + 900, f"{len(pares)} achados que eu amei", fonte("Medium", 40), (247, 200, 222), TINTA, 40, 16, cx=510)
        d.text((80 + (860 - d.textlength("arrasta pro lado  »", font=fonte("Medium", 36))) / 2, yp + 24), "arrasta pro lado  »",
               font=fonte("Medium", 36), fill=CINZA)
        brilhos(d, ((150, 260, 30), (200, 320, 16), (860, y + 820, 28), (810, y + 870, 14)), ROSA)
        im.save(os.path.join(out, "T00-capa.png"))
        # produtos
        for k, (i, f) in enumerate(pares, 2):
            im = Image.new("RGB", (W, H), OFF); d = ImageDraw.Draw(im)
            cartao(im, f, (90, 230, 930, 1250))
            d = ImageDraw.Draw(im)
            pilula(d, 262, f"nº {k - 1}", fonte("Medium", 32), (255, 255, 255), TINTA, 24, 8, cx=170)
            fn = fonte("Lora-SemiBold", 52); y = 1310
            for l in quebra(d, i["nome"], fn, 840, 2):
                d.text((90 + (840 - d.textlength(l, font=fn)) / 2, y), l, font=fn, fill=TINTA); y += 64
            t = "achadinho da Lupinha"; fi = fonte("Lora-Italic-Regular", 40)
            d.text((90 + (840 - d.textlength(t, font=fi)) / 2, y + 14), t, font=fi, fill=ROSA)
            ft = fonte("Medium", 30)
            d.text((90, 150), "@lupinhadaari", font=ft, fill=CINZA)
            d.text((930 - d.textlength(f"{k}/{n}", font=ft), 150), f"{k}/{n}", font=ft, fill=CINZA)
            im.save(os.path.join(out, f"T{k - 1:02d}.png"))
        # final
        im = foto_cheia(hero, W, H, 0.62); d = ImageDraw.Draw(im)
        fb = fonte("Bold", 96)
        for yy, t in ((620, "QUAL VOCÊ"), (730, "ESCOLHERIA?")):
            d.text((90 + (840 - d.textlength(t, font=fb)) / 2, yy), t, font=fb, fill=CREME)
        t = "comenta o número"; fm = fonte("Medium", 52)
        tw = d.textlength(t, font=fm)
        d.text((90 + (840 - tw) / 2, 900), t, font=fm, fill=CREME)
        d.ellipse((90 + (840 - tw) / 2 - 40, 880, 90 + (840 + tw) / 2 + 40, 990), outline=MENTA, width=6)
        pilula(d, 1080, "segue @lupinhadaari pra mais achados", fonte("Medium", 38), MENTA, ROXO_ESC, 36, 16, cx=510)
        for x, y, r, c in ((180, 520, 30, (250, 226, 150)), (860, 540, 34, (240, 190, 215)), (200, 1250, 26, MENTA), (840, 1260, 28, (255, 255, 255))):
            estrela(d, x, y, r, c)
        im.save(os.path.join(out, f"T{n - 1:02d}-final.png"))
        return n
    finally:
        W, H = W0, H0
