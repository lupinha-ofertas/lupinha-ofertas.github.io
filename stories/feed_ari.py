"""Carrossel do FEED (1080x1350) no modelo da Ari (o das artes que ela posta).

Slides:
  capa     foto cheia escurecida, pílula do nicho, "TUDO O QUE EU / COMPRARIA / essa semana / na Shopee"
           e pílula "até X% OFF" (só com desconto comprovado) ou "N achadinhos";
  produto  foto cheia (ou fundo bege quando a foto é de fundo branco), título em caixa alta,
           subtítulo em itálico, pílula rosa ("preço de achadinho" ou "-X% OFF") e creme (vendidos/frete),
           "por" / "a partir de" + preço grande, nota, "link nos stories" e "NN/TT arrasta →";
  final    "GOSTOU? salva pra não perder" com 3 pílulas.
Nada inventado: preço, desconto e vendas vêm do robô (o mesmo das artes dos stories).
"""
import os
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat

import story_artes
from carrossel_artes import sujeira

AQUI = os.path.dirname(os.path.abspath(__file__))
FONTES = os.path.join(AQUI, "assets", "fontes")
W, H = 1080, 1350
AMARELO = (255, 241, 196)          # título e preço sobre a foto
BRANCO = (255, 255, 255)
ROSA_PILULA, VINHO = (247, 188, 213), (142, 31, 69)
CREME_PILULA, MARROM = (255, 244, 234), (74, 42, 32)
BEGE, FRAMBOESA = (243, 234, 224), (201, 66, 92)


def fonte(nome, tam):
    if nome.startswith("Lora"):
        f = ImageFont.truetype(os.path.join(FONTES, "Lora-Italic-Variable.ttf"), tam)
        try:
            f.set_variation_by_name("Regular")
        except Exception:
            pass
        return f
    return ImageFont.truetype(os.path.join(FONTES, f"Poppins-{nome}.ttf"), tam)


# ---------- texto ----------

def quebra(d, t, f, larg, maxl=2):
    linhas, l = [], ""
    for p in t.split():
        if d.textlength((l + " " + p).strip(), font=f) <= larg:
            l = (l + " " + p).strip()
        else:
            if l:
                linhas.append(l)
            l = p
    linhas.append(l)
    return linhas[:maxl] if len(linhas) <= maxl else None


def titulo_e_sub(p):
    """Título curto (caixa alta) + subtítulo em itálico, tirados do nome curto.
    "Kit 3 Potes De Vidro Herméticos com Trava" → "POTES DE VIDRO HERMÉTICOS" / "kit com 3 · com trava"."""
    if p.get("titulo_feed"):
        return p["titulo_feed"], p.get("subtitulo_feed", "")
    nome = story_artes.titulo(p, 60)
    sub = []
    m = re.match(r"(?i)kit\s+(?:com\s+)?(\d+)\s+(.*)", nome)
    if m:
        sub.append(f"kit com {m.group(1)}")
        nome = m.group(2)
    elif re.match(r"(?i)kit\s+(de\s+|com\s+)?", nome) and len(nome.split()) > 3:
        sub.append("kit")
        nome = re.sub(r"(?i)^kit\s+(de\s+|com\s+)?", "", nome)
    partes = re.split(r"(?i)\s(com|para|pra)\s", nome, maxsplit=1)
    tit = partes[0]
    detalhe = f"{partes[1].lower()} {partes[2].lower()}" if len(partes) == 3 else ""
    palavras = tit.split()
    resto = []
    while len(" ".join(palavras)) > 24 and len(palavras) > 2:  # título curto; o resto vira subtítulo
        resto.insert(0, palavras.pop())
    while len(palavras) > 2 and (len(palavras[-1]) <= 2 or palavras[-1].lower() in ("de", "da", "do", "das", "dos", "e", "em")):
        resto.insert(0, palavras.pop())  # título não termina em "DE", "E"...
    if resto:
        detalhe = (" ".join(resto).lower() + (" " + detalhe if detalhe else "")).strip()
    if detalhe:
        sub.append(detalhe)
    texto = " · ".join(sub)
    if len(texto) > 36:
        texto = texto[:36].rsplit(" ", 1)[0]
    texto = re.sub(r"(?i)(\s(de|da|do|e|com|para|em|·))+$", "", texto)
    return " ".join(palavras).upper(), texto


def _sombra_texto(im, xy, t, f, cor, raio=10, alfa=150):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text(xy, t, font=f, fill=(20, 10, 10, alfa))
    sh = sh.filter(ImageFilter.GaussianBlur(raio))
    im.paste(sh, (0, 3), sh)
    ImageDraw.Draw(im).text(xy, t, font=f, fill=cor)


def centro(im, y, t, f, cor, sombra=True):
    d = ImageDraw.Draw(im)
    x = (W - d.textlength(t, font=f)) / 2
    if sombra:
        _sombra_texto(im, (x, y), t, f, cor)
    else:
        d.text((x, y), t, font=f, fill=cor)


def pilula(im, cx, cy, t, f, fundo, cor, ang=0, padx=34, pady=14):
    d = ImageDraw.Draw(im)
    tw = d.textlength(t, font=f)
    a = f.getbbox("Ag")
    h = a[3] - a[1] + 2 * pady
    w = int(tw + 2 * padx)
    p = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    dp = ImageDraw.Draw(p)
    dp.rounded_rectangle((20, 24, w + 20, h + 24), h // 2, fill=(40, 20, 20, 60))
    p = p.filter(ImageFilter.GaussianBlur(6))
    dp = ImageDraw.Draw(p)
    dp.rounded_rectangle((20, 20, w + 20, h + 20), h // 2, fill=fundo)
    dp.text((20 + padx, 20 + pady - a[1]), t, font=f, fill=cor)
    p = p.rotate(ang, resample=Image.BICUBIC, expand=True)
    im.paste(p, (int(cx - p.width / 2), int(cy - p.height / 2)), p)


def brilho(d, x, y, r, cor=BRANCO):
    d.polygon([(x, y - r), (x + r * .18, y - r * .18), (x + r, y), (x + r * .18, y + r * .18),
               (x, y + r), (x - r * .18, y + r * .18), (x - r, y), (x - r * .18, y - r * .18)], fill=cor)


def lupa(d, x, y, cor):
    d.ellipse((x, y, x + 22, y + 22), outline=cor, width=5)
    d.line((x + 19, y + 19, x + 30, y + 30), fill=cor, width=6)


def topo(im, cor):
    d = ImageDraw.Draw(im)
    f = fonte("Bold", 28)
    t = "@lupinhadaari"
    tw = d.textlength(t, font=f)
    x = (W - tw - 42) / 2
    lupa(d, x, 46, cor)
    d.text((x + 42, 40), t, font=f, fill=cor)


def seta(tam):
    return ImageFont.truetype(os.path.join(FONTES, "Inter-Medium.otf"), tam)


def com_seta(d, x, y, t, f, cor):
    """Escreve "t →" (a seta vem da Inter, que tem o símbolo). Devolve a largura."""
    fs = seta(f.size)
    d.text((x, y), t, font=f, fill=cor)
    w = d.textlength(t, font=f)
    d.text((x + w, y + f.size * .08), " →", font=fs, fill=cor)
    return w + d.textlength(" →", font=fs)


def largura_seta(d, t, f):
    return d.textlength(t, font=f) + d.textlength(" →", font=seta(f.size))


def rodape(im, k, n, cor):
    d = ImageDraw.Draw(im)
    f = fonte("Medium", 26)
    d.text((50, H - 52), "link nos stories", font=f, fill=cor)
    t = f"{k:02d}/{n:02d}  arrasta"
    com_seta(d, W - 50 - largura_seta(d, t, f), H - 52, t, f, cor)


# ---------- fundo ----------

def fundo_branco(foto):
    """Foto de produto em fundo liso claro (vai na versão bege)."""
    g = foto.convert("L").resize((200, 200))
    borda = Image.new("L", (200, 200), 255)
    ImageDraw.Draw(borda).rectangle((8, 8, 191, 191), fill=0)
    st = ImageStat.Stat(g, borda)
    return st.mean[0] > 225 and st.stddev[0] < 18


def foto_cheia(foto, escuro_topo=.55, escuro_base=.75):
    im = ImageOps.fit(foto.convert("RGB"), (W, H), centering=(.5, .5))
    grad = Image.new("L", (1, H))
    for y in range(H):
        t = y / H
        a = escuro_topo * max(0, 1 - t / .38) + escuro_base * max(0, (t - .55) / .45)
        grad.putpixel((0, y), int(255 * min(.85, a + .12)))
    grad = grad.resize((W, H))
    return Image.composite(Image.new("RGB", (W, H), (25, 15, 15)), im, grad)


def foto_no_bege(foto):
    im = Image.new("RGB", (W, H), BEGE)
    f = foto.convert("RGB")
    f.thumbnail((860, 560), Image.LANCZOS)
    m = Image.new("L", f.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, f.width - 1, f.height - 1), 28, fill=255)
    im.paste(f, ((W - f.width) // 2, 420 + (560 - f.height) // 2), m)
    return im


# ---------- slides ----------

def slide_produto(p, foto, k, n):
    bege = fundo_branco(foto)
    im = foto_no_bege(foto) if bege else foto_cheia(foto)
    d = ImageDraw.Draw(im)
    cor_tit, cor_txt, cor_preco = (MARROM, MARROM, FRAMBOESA) if bege else (AMARELO, BRANCO, AMARELO)
    sombra = not bege
    topo(im, MARROM if bege else BRANCO)
    brilho(d, 80, 140, 20, FRAMBOESA if bege else BRANCO)
    brilho(d, 1000, 300, 16, FRAMBOESA if bege else BRANCO)

    tit, sub = titulo_e_sub(p)
    tam = 96
    while True:
        f = fonte("Bold", tam)
        ls = quebra(d, tit, f, 900, 2)
        if ls or tam <= 60:
            break
        tam -= 6
    ls = ls or [tit]
    y = 100
    for l in ls:
        centro(im, y, l, f, cor_tit, sombra)
        y += int(tam * 1.0)
    if sub:
        centro(im, y + 14, sub, fonte("Lora", 62), FRAMBOESA if bege else BRANCO, sombra)

    # pílulas
    off = story_artes.desconto_comprovado(p)
    rosa = f"-{off}% OFF" if off else "preço de achadinho"
    pilula(im, 300, 1000, rosa, fonte("Bold", 40), ROSA_PILULA, VINHO, ang=-2)
    chip = story_artes.chip(p)
    if chip:
        pilula(im, 790, 1000, chip.replace("+", "").replace(" mil vendidos", "mil+ vendidos") if "mil" in chip else chip,
               fonte("Bold", 38), CREME_PILULA, MARROM, ang=2)

    # preço
    amazon = p["loja"] == "Amazon" or not p.get("preco")
    if amazon:
        centro(im, 1130, "confere o preço no link", fonte("Bold", 70), cor_preco, sombra)
    else:
        pre = "a partir de" if story_artes.a_partir(p) else "por"
        fm = fonte("Medium", 40)
        if off:
            de = f"R$ {p['preco_antigo']}"
            t1, t2 = "de ", f"  {pre}"
            w1, wd, w2 = (d.textlength(x, font=fm) for x in (t1, de, t2))
            x = (W - w1 - wd - w2) / 2
            for t, dx in ((t1, 0), (de, w1), (t2, w1 + wd)):
                _sombra_texto(im, (x + dx, 1070), t, fm, cor_txt) if sombra else d.text((x + dx, 1070), t, font=fm, fill=cor_txt)
            ImageDraw.Draw(im).line((x + w1, 1098, x + w1 + wd, 1098), fill=cor_txt, width=3)
        else:
            centro(im, 1070, pre, fm, cor_txt, sombra)
        centro(im, 1110, f"R$ {p['preco']}", fonte("Bold", 130), cor_preco, sombra)
        centro(im, 1250, story_artes.nota(p), fonte("Regular", 34), cor_txt, sombra)
    rodape(im, k, n, MARROM if bege else BRANCO)
    return im


def _nicho(produtos):
    cats = [re.sub(r"[^\w\s&]", "", p.get("categoria", "")).strip().lower() for p in produtos]
    cats = [c for c in cats if c]
    if not cats:
        return "achadinhos"
    top = max(set(cats), key=cats.count)
    return {"casa": "casa & cozinha"}.get(top, top) if cats.count(top) * 2 > len(cats) else "achadinhos"


def foto_capa(fotos):
    """A foto mais limpa (pouca escrita), preferindo foto de ambiente à de fundo branco."""
    return min(fotos, key=lambda f: (fundo_branco(f), sujeira(f)))


def capa(produtos, fotos, linhas):
    hero = foto_capa(fotos)
    im = Image.blend(foto_cheia(hero, .6, .7), Image.new("RGB", (W, H), (25, 15, 15)), .3)  # texto no meio: mais escuro
    d = ImageDraw.Draw(im)
    topo(im, BRANCO)
    l1, l2, l3, l4 = linhas
    pilula(im, 250, 585, _nicho(produtos), fonte("Bold", 36), ROSA_PILULA, VINHO, ang=-2)
    centro(im, 640, l1, fonte("Bold", 96), AMARELO)
    f2 = fonte("Bold", 150)
    while d.textlength(l2, font=f2) > 980:
        f2 = fonte("Bold", f2.size - 8)
    centro(im, 735, l2, f2, AMARELO)
    centro(im, 925, l3, fonte("Bold", 76), ROSA_PILULA)
    centro(im, 1010, l4, fonte("Lora", 140), BRANCO)
    offs = [int(o) for o in (story_artes.desconto_comprovado(p) for p in produtos) if o]
    pilula(im, 820, 1225, f"até {max(offs)}% OFF" if offs else f"{len(produtos)} achadinhos",
           fonte("Bold", 44), CREME_PILULA, MARROM, ang=-3)
    for x, y, r in ((920, 610, 22), (990, 960, 16), (140, 1100, 18)):
        brilho(d, x, y, r)
    f = fonte("Medium", 30)
    t = "arrasta pro lado e confere"
    com_seta(d, (W - largura_seta(d, t, f)) / 2, H - 70, t, f, BRANCO)
    return im


def final(fotos, pilulas):
    hero = foto_capa(fotos)
    im = ImageOps.fit(hero.convert("RGB"), (W, H)).filter(ImageFilter.GaussianBlur(14))
    im = Image.blend(im, Image.new("RGB", (W, H), (40, 25, 20)), .55)
    d = ImageDraw.Draw(im)
    topo(im, BRANCO)
    centro(im, 300, "GOSTOU?", fonte("Bold", 150), AMARELO)
    centro(im, 470, "salva pra não perder", fonte("Lora", 92), BRANCO)
    for k, (t, cor, ang) in enumerate(zip(pilulas, (ROSA_PILULA, CREME_PILULA, ROSA_PILULA), (2, -2, 1))):
        pilula(im, W // 2, 690 + k * 120, t, fonte("Bold", 40), cor, VINHO, ang=ang)
    centro(im, 1100, "@lupinhadaari", fonte("Bold", 80), AMARELO)
    brilho(d, 170, 330, 22); brilho(d, 920, 520, 20); brilho(d, 900, 1150, 16)
    return im


def gerar(produtos, fotos, pasta, capa_linhas, pilulas_final):
    """Salva F00-capa.png, F01..Fnn e Fnn-final.png. Devolve a quantidade de slides."""
    os.makedirs(pasta, exist_ok=True)
    for velho in os.listdir(pasta):
        if velho.endswith(".png"):
            os.remove(os.path.join(pasta, velho))
    n = len(produtos) + 2
    capa(produtos, fotos, capa_linhas).save(os.path.join(pasta, "F00-capa.png"))
    for k, (p, f) in enumerate(zip(produtos, fotos), 1):
        slide_produto(p, f, k + 1, n).save(os.path.join(pasta, f"F{k:02d}.png"))
    final(fotos, pilulas_final).save(os.path.join(pasta, f"F{n - 1:02d}-final.png"))
    return n
