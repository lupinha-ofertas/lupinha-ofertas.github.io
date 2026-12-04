"""Stories 1080x1920 no modelo da Ari (o mesmo das artes que ela posta à mão).

Medidas e regras: skill "stories-achados-lupinha".
  - fundo framboesa, dois círculos e 4 brilhinhos;
  - cabeçalho "ACHADOS NA SHOPEE" + "seleção da Lupinha";
  - card da foto 640x580 com selo redondo ("-X% OFF" só com desconto comprovado; senão "SÓ R$ X")
    e chip ("+N mil vendidos", "Frete grátis"...);
  - nome curto, "preço de achadinho" (ou "de R$ X" riscado), preço grande e nota;
  - "COMPRE PELO LINK 👇" + caixa tracejada para o adesivo de link (bem acima do fim da tela).
Capa (00): lupa grande, "Achados / na Shopee", grade de miniaturas com a etiqueta de cada uma.
Nada é inventado: preço, desconto e vendas vêm do robô.
"""
import base64
import html
import re
from functools import lru_cache
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parent / "assets"
FONTES = ASSETS / "fontes"

FUNDO, CIRCULO, ROSA_CLARO, CREME, CHIP = "#C9425C", "#CD5068", "#F4D0CD", "#FFF4EA", "#962640"
LOJA_TITULO = {"Shopee": "NA SHOPEE", "Mercado Livre": "NO MERCADO LIVRE", "Amazon": "NA AMAZON", "Shein": "NA SHEIN"}


def _b64(arq: Path) -> str:
    return base64.b64encode(arq.read_bytes()).decode()


@lru_cache(maxsize=1)
def _css_fontes() -> str:
    pesos = {500: "Inter-Medium.otf", 800: "Inter-ExtraBold.otf", 900: "Inter-Black.otf"}
    return "".join(f"@font-face{{font-family:'InterL';font-weight:{w};src:url(data:font/otf;base64,{_b64(FONTES / a)})}}"
                   for w, a in pesos.items())


@lru_cache(maxsize=1)
def _maozinha() -> str:
    return f"data:image/png;base64,{_b64(ASSETS / 'maozinha.png')}"


def _foto_uri(arq: Path) -> str:
    tipo = "png" if arq.suffix.lower() == ".png" else "webp" if arq.suffix.lower() == ".webp" else "jpeg"
    return f"data:image/{tipo};base64,{_b64(arq)}"


def lupa(tam: int, cor: str = CREME, fundo: str = FUNDO) -> str:
    """Lupa com coração (o símbolo da Lupinha), em SVG."""
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 100 100" style="flex-shrink:0">'
            f'<line x1="62" y1="62" x2="90" y2="90" stroke="{cor}" stroke-width="11" stroke-linecap="round"/>'
            f'<circle cx="41" cy="41" r="35" fill="{cor}"/>'
            f'<circle cx="41" cy="41" r="23" fill="{fundo}"/>'
            f'<path transform="translate(41,33) scale(.27)" d="M0 30 C0 -5 -50 -12 -50 22 C-50 52 -14 72 0 88 '
            f'C14 72 50 52 50 22 C50 -12 0 -5 0 30Z" fill="{cor}"/></svg>')


def _brilho(x: int, y: int, t: int) -> str:
    return (f'<svg style="position:absolute;left:{x - t // 2}px;top:{y - t // 2}px" width="{t}" height="{t}" viewBox="0 0 10 10">'
            f'<path d="M5 0 Q5.6 4.4 10 5 Q5.6 5.6 5 10 Q4.4 5.6 0 5 Q4.4 4.4 5 0Z" fill="{ROSA_CLARO}"/></svg>')


def _fundo() -> str:
    return (f'<div style="position:absolute;left:740px;top:-220px;width:660px;height:660px;border-radius:50%;background:{CIRCULO}"></div>'
            f'<div style="position:absolute;left:-240px;top:1460px;width:600px;height:600px;border-radius:50%;background:{CIRCULO}"></div>'
            + _brilho(150, 170, 46) + _brilho(930, 560, 34) + _brilho(110, 1180, 38) + _brilho(980, 1420, 46))


def _pagina(miolo: str) -> str:
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>{_css_fontes()}
html,body{{margin:0}}*{{box-sizing:border-box}}
.tela{{width:1080px;height:1920px;position:relative;overflow:hidden;background:{FUNDO};font-family:'InterL',sans-serif;color:{CREME}}}
.c{{position:absolute;left:0;right:0;text-align:center}}</style></head>
<body><div class="tela">{_fundo()}{miolo}</div></body></html>'''


# ---------- textos ----------

LIXO = re.compile(r"\b(promo[cç][aã]o|original|envio r[aá]pido|pronta entrega|oferta|lan[cç]amento|novo|nova|"
                  r"barato|imperd[ií]vel|frete gr[aá]tis|top)\b", re.I)


def titulo(p: dict, max_chars: int = 42) -> str:
    """Nome curto para a arte: sem [OFFICIAL], sem lista de tamanhos, até ~2 linhas."""
    if p.get("titulo"):
        return p["titulo"]
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)|[\"“”]", " ", p["nome"])
    t = re.split(r"\s[/|–-]\s|,|\s\+\s|/", t)[0]
    t = LIXO.sub(" ", t)
    palavras = t.split()
    if palavras and sum(c.isupper() for c in t) > 0.7 * sum(c.isalpha() for c in t):  # TUDO EM MAIÚSCULA
        palavras = [w.capitalize() if len(w) > 3 else w.lower() for w in palavras]
    saida = ""
    for w in palavras:
        if len(saida) + len(w) + 1 > max_chars:
            break
        saida = f"{saida} {w}".strip()
    while saida and re.search(r"\s(e|de|da|do|com|para|pra|p/|em|anti|dia|[A-Z]{1,2}|\w)$", saida, re.I):  # não termina em "de", "com"...
        saida = saida.rsplit(" ", 1)[0]
    return saida or p["nome"][:max_chars]


def vendas(p: dict) -> int | None:
    m = re.search(r"([\d.]+)\+ vendidos", p.get("msg", ""))
    return int(m.group(1).replace(".", "")) if m else None


def chip(p: dict) -> str | None:
    v = vendas(p)
    if v and v >= 1000:
        return f"+{v // 1000} mil vendidos"
    if v and v >= 100:
        return f"+{v // 100 * 100} vendidos"
    if "frete grátis" in p.get("msg", "").lower():
        return "Frete grátis"
    return None


def desconto_comprovado(p: dict) -> str | None:
    """Só o De/Por que o robô provou pelo nosso histórico aparece na mensagem como "De ~R$ X~"."""
    return p.get("desconto") if p.get("preco_antigo") and "De ~" in p.get("msg", "") else None


def a_partir(p: dict) -> bool:
    return "a partir de" in p.get("msg", "").lower()


def _sem_centavos(preco: str) -> str:
    inteiro, _, cent = preco.partition(",")
    return inteiro if len(inteiro.replace(".", "")) >= 3 or cent in ("", "00") else preco


def nota(p: dict) -> str:
    if p.get("cupom"):
        return f"com o cupom {p['cupom']}"
    if p.get("parcelas"):
        return f"ou {p['parcelas']}"
    return "preço pode mudar a qualquer momento"


def etiqueta(p: dict) -> str:
    """Texto da etiqueta da miniatura na capa."""
    off = desconto_comprovado(p)
    if off:
        return f"-{off}%"
    return f"R${_sem_centavos(p['preco'])}" if p.get("preco") else "ver preço"


# ---------- story de produto ----------

def cor_borda(foto: Path) -> str:
    """Cor do fundo do card = pixel da borda esquerda, a meia altura (foto de produto em fundo liso)."""
    try:
        im = Image.open(foto).convert("RGB")
        r, g, b = im.getpixel((2, im.height // 2))
        return f"rgb({r},{g},{b})"
    except Exception:
        return "#FFFFFF"


def _cabecalho(loja: str, sub: str, y: int = 250) -> str:
    return (f'<div class="c" style="top:{y - 48}px;display:flex;justify-content:center;align-items:center;gap:22px">'
            f'{lupa(84)}<div style="font-size:44px;font-weight:800;letter-spacing:-.5px">ACHADOS {LOJA_TITULO.get(loja, "DO DIA")}</div></div>'
            f'<div class="c" style="top:{y + 70}px;font-size:34px;font-weight:500;color:{ROSA_CLARO}">{html.escape(sub)}</div>')


def montar_story(p: dict, foto: Path, posicao: str = "") -> str:
    off = desconto_comprovado(p)
    amazon = p["loja"] == "Amazon" or not p.get("preco")
    nome = titulo(p)
    linhas_nome = 1 if len(nome) <= 30 else 2
    topo = 1062 + (28 if linhas_nome == 1 else 0)

    if off:
        selo = (f'<div style="font-size:60px;font-weight:900;line-height:1;letter-spacing:-1px">-{off}%</div>'
                f'<div style="font-size:30px;font-weight:800;margin-top:4px">OFF</div>')
    elif amazon:
        selo = ('<div style="font-size:34px;font-weight:900;line-height:1.05">ACHADO</div>'
                '<div style="font-size:26px;font-weight:800;margin-top:4px">DO DIA</div>')
    else:
        preco_selo = _sem_centavos(p["preco"])
        tam = 34 if len(preco_selo) <= 4 else 28
        selo = (f'<div style="font-size:48px;font-weight:900;line-height:1">SÓ</div>'
                f'<div style="font-size:{tam}px;font-weight:800;margin-top:6px">R${preco_selo}</div>')
    txt_chip = chip(p)
    chip_html = (f'<div style="position:absolute;right:240px;top:984px;background:{CHIP};border-radius:999px;padding:12px 28px;'
                 f'font-size:30px;font-weight:800;white-space:nowrap">{html.escape(txt_chip)}</div>') if txt_chip else ""

    if amazon:
        precos = (f'<div style="font-size:34px;font-weight:500;color:{ROSA_CLARO}">achadinho da Amazon</div>'
                  f'<div style="font-size:64px;font-weight:900;margin-top:18px">confere o preço no link</div>'
                  f'<div style="font-size:30px;font-weight:500;color:{ROSA_CLARO};margin-top:14px">o preço muda ao longo do dia</div>')
    else:
        linha = (f'<span style="text-decoration:line-through">de R$ {p["preco_antigo"]}</span>' if off
                 else "preço de achadinho")
        pre = "a partir de" if a_partir(p) else "por"
        precos = (f'<div style="font-size:34px;font-weight:500;color:{ROSA_CLARO}">{linha}</div>'
                  f'<div style="display:flex;justify-content:center;align-items:baseline;gap:14px;margin-top:2px">'
                  f'<span style="font-size:38px;font-weight:500">{pre}</span>'
                  f'<span style="font-size:96px;font-weight:900;letter-spacing:-2px;line-height:1.15">R$ {p["preco"]}</span></div>'
                  f'<div style="font-size:30px;font-weight:500;color:{ROSA_CLARO}">{html.escape(nota(p))}</div>')

    miolo = (
        _cabecalho(p["loja"], "seleção da Lupinha")
        # card da foto
        + f'<div style="position:absolute;left:220px;top:440px;width:640px;height:580px;border-radius:44px;overflow:hidden;'
          f'background:{cor_borda(foto)};box-shadow:0 18px 40px rgba(80,10,30,.28)">'
          f'<img src="{_foto_uri(foto)}" style="width:100%;height:100%;object-fit:contain;display:block"></div>'
        + chip_html
        # selo redondo
        + f'<div style="position:absolute;left:182px;top:402px;width:190px;height:190px;border-radius:50%;background:{CREME};'
          f'border:6px solid {FUNDO};box-shadow:0 0 0 0 transparent;color:{FUNDO};display:flex;flex-direction:column;'
          f'align-items:center;justify-content:center;text-align:center">{selo}</div>'
        # nome + preço
        + f'<div class="c" style="top:{topo}px;padding:0 90px">'
          f'<div style="font-size:44px;font-weight:800;line-height:1.27;letter-spacing:-.3px;max-width:900px;margin:0 auto">'
          f'{html.escape(nome)}</div><div style="margin-top:10px">{precos}</div></div>'
        # área do link
        + f'<div class="c" style="top:1418px;display:flex;justify-content:center;align-items:center;gap:10px">'
          f'<span style="font-size:40px;font-weight:800;letter-spacing:-.3px">COMPRE PELO LINK</span>'
          f'<img src="{_maozinha()}" style="height:46px"></div>'
        + f'<div style="position:absolute;left:290px;top:1478px;width:500px;height:104px;border:4px dashed {CREME};border-radius:26px;'
          f'display:flex;align-items:center;justify-content:center;font-size:34px;font-weight:500">sticker de link aqui</div>'
        + f'<div class="c" style="top:1796px;font-size:32px;font-weight:500;color:{ROSA_CLARO}">'
          f'{html.escape(posicao + "  •  ") if posicao else ""}@lupinhadaari</div>'
    )
    return _pagina(miolo)


# ---------- capa ----------

def montar_capa(produtos: list[dict]) -> str:
    """Capa dos stories: lupa, título em 2 linhas e a grade com até 16 miniaturas."""
    lojas = {p["loja"] for p in produtos}
    loja = lojas.pop() if len(lojas) == 1 else ""
    grande = {"Shopee": "na Shopee", "Mercado Livre": "no Meli", "Amazon": "na Amazon", "Shein": "na Shein"}.get(loja, "do dia")
    offs = [int(o) for o in (desconto_comprovado(p) for p in produtos) if o]
    sub = f"{len(produtos)} achadinhos" + (f" • até {max(offs)}% off" if offs else " • seleção da Lupinha")
    itens = produtos[:16]
    por_linha = 3 if len(itens) <= 9 else 4
    lado = 250 if por_linha == 3 else 196
    gap = 16
    linhas = [itens[i:i + por_linha] for i in range(0, len(itens), por_linha)]
    grade = ""
    for k, linha in enumerate(linhas):
        largura = len(linha) * lado + (len(linha) - 1) * gap
        x0 = (1080 - largura) // 2
        for j, p in enumerate(linha):
            x, y = x0 + j * (lado + gap), 660 + k * (lado + gap)
            grade += (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{lado}px;height:{lado}px;border-radius:22px;'
                      f'overflow:hidden;background:{cor_borda(p["_foto"])}"><img src="{_foto_uri(p["_foto"])}" '
                      f'style="width:100%;height:100%;object-fit:cover;display:block">'
                      f'<div style="position:absolute;left:10px;top:10px;background:{FUNDO};border-radius:999px;padding:4px 14px;'
                      f'font-size:{26 if por_linha == 4 else 30}px;font-weight:800">{html.escape(etiqueta(p))}</div></div>')
    fim = 660 + len(linhas) * (lado + gap)
    miolo = (f'<div class="c" style="top:140px;display:flex;justify-content:center">{lupa(170)}</div>'
             f'<div class="c" style="top:356px;font-size:64px;font-weight:500">Achados</div>'
             f'<div class="c" style="top:425px;font-size:{120 if len(grande) <= 9 else 100}px;font-weight:900;letter-spacing:-2px;line-height:1.1">{grande}</div>'
             f'<div class="c" style="top:578px;font-size:36px;font-weight:500;color:{ROSA_CLARO}">{html.escape(sub)}</div>'
             + grade
             + f'<div class="c" style="top:{min(fim + 34, 1700)}px;font-size:40px;font-weight:800">arrasta pro lado e confere →</div>'
             f'<div class="c" style="top:1796px;font-size:32px;font-weight:500;color:{ROSA_CLARO}">@lupinhadaari</div>')
    return _pagina(miolo)
