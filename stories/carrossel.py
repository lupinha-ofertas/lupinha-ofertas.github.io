"""Carrossel do feed 2x por semana (no lugar dos 5 posts por dia), no estilo feed-clean.

  terça:  "Achados da semana"      → lista completa (até 8 produtos)
  sábado: "Qual você escolheria?"  → comparação: 4 opções, a pessoa comenta o número

Os produtos são os do pacote do dia, na ordem de prioridade (nº 1 primeiro), só com foto.
Preço: o do dia. "De/Por" só se o robô comprovou pelo histórico próprio (nunca o da loja).
Legenda segue o plano do Instagram: gancho, lista, CTA, salva/segue, aviso de afiliado, 3 a 5 hashtags.
"""
import re
from pathlib import Path

from PIL import Image

import carrossel_artes

# dia da semana (0 = segunda) → (tema da capa, palavra do comentário, quantos produtos, horário)
PLANO = {1: ("Achados da semana", "EU QUERO", 8, "12:00"),
         5: ("Qual você escolheria?", "EU QUERO", 4, "12:00")}
HASHTAGS = "#achadinhos #achadinhosshopee #casaorganizada #lupinhadaari"
MAX_LEGENDA = 900


def plano(dia):
    return PLANO.get(dia.weekday())


def _num(txt):
    try:
        return float(str(txt).replace(".", "").replace(",", "."))
    except (TypeError, ValueError):
        return None


def item(p):
    """Formato do carrossel_artes: nome, por, de, off (só desconto comprovado)."""
    off = int(p["desconto"]) if p.get("desconto") and p.get("preco_antigo") else None
    return {"nome": p["nome"], "por": _num(p.get("preco")), "de": _num(p["preco_antigo"]) if off else None, "off": off}


def nome_curto(nome, palavras=6):
    """Nome para a legenda: sem [OFFICIAL], aspas e barras; só as primeiras palavras."""
    limpo = re.sub(r"\[[^\]]*\]|[\"“”/|]", " ", nome)
    return " ".join(limpo.split()[:palavras]).rstrip(" -–,:;")


def legenda(tema, kw, produtos, sabado=False):
    gancho = ("Qual desses você levaria pra casa? 👀 Comenta o número!" if sabado
              else "Os achados que mais valeram a pena essa semana ✨")
    linhas = []
    for k, p in enumerate(produtos, 1):
        preco = f" · R$ {p['preco']}" if p.get("preco") else ""
        linhas.append(f"{k}. {nome_curto(p['nome'])}{preco}")
    fim = (f"\n\nComenta \"{kw}\" que eu te mando os links no direct 💌\n📌 Salva pra não perder\n"
           f"➕ Segue a @lupinhadaari\n\nPreços podem mudar • contém links de afiliado\n{HASHTAGS}")
    texto = f"{gancho}\n\n" + "\n".join(linhas) + fim
    while len(texto) > MAX_LEGENDA and linhas:  # corta a lista, nunca o aviso
        linhas.pop()
        texto = f"{gancho}\n\n" + "\n".join(linhas) + fim
    return texto


def gerar(com_foto, dia, pasta: Path):
    """Gera as artes se for dia de carrossel. Devolve (arquivos, legenda, horario) ou None."""
    p = plano(dia)
    if not p:
        return None
    tema, kw, quantos, hora = p
    escolhidos = [x for x in com_foto if x.get("tipo") != "reserva"][:quantos]
    if len(escolhidos) < 2:
        return None
    fotos = [Image.open(x["_foto"]) for x in escolhidos]
    carrossel_artes.gerar([item(x) for x in escolhidos], fotos, str(pasta), tema, kw, estilo="clean")
    arquivos = sorted(pasta.glob("F*.png"))
    return arquivos, legenda(tema, kw, escolhidos, sabado=dia.weekday() == 5), hora
