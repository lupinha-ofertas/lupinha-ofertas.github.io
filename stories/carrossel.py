"""Carrossel do feed 2x por semana (no lugar dos 5 posts por dia), no modelo da Ari (stories/feed_ari.py).

  terça:  "Achados da semana"      → lista completa (até 8 produtos)
  sábado: "Qual você escolheria?"  → comparação: 4 opções, a pessoa comenta o número

Os produtos são os do pacote do dia, na ordem de prioridade (nº 1 primeiro), só com foto.
Preço: o do dia. "De/Por" só se o robô comprovou pelo histórico próprio (nunca o da loja).
Legenda segue o plano do Instagram: gancho, lista, CTA, salva/segue, aviso de afiliado, 3 a 5 hashtags.
"""
import re
from pathlib import Path

from PIL import Image

import feed_ari

# dia da semana (0 = segunda) → (tema da capa, palavra do comentário, quantos produtos, horário)
PLANO = {1: ("Achados da semana", "EU QUERO", 8, "12:00"),
         5: ("Qual você escolheria?", "EU QUERO", 4, "12:00")}
# textos da capa (4 linhas) e das 3 pílulas do slide final, igual às artes da Ari
CAPA = {1: ("TUDO O QUE EU", "COMPRARIA", "essa semana", "na Shopee"),
        5: ("QUAL VOCÊ", "ESCOLHERIA?", "comenta o número", "na Shopee")}
FINAL = {1: ("1. os links estão nos stories", "2. comenta seu favorito", "3. me segue: achadinho todo dia"),
         5: ("1. os links estão nos stories", "2. comenta o número", "3. me segue: achadinho todo dia")}
HASHTAGS = "#achadinhos #achadinhosshopee #casaorganizada #lupinhadaari"
MAX_LEGENDA = 900


def plano(dia):
    return PLANO.get(dia.weekday())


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
    fim = ("\n\n🔗 Os links estão nos stories de hoje\n💬 Comenta " + ("o número que você escolheria" if sabado else "seu favorito")
           + "\n📌 Salva pra não perder\n"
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
    lojas = {x["loja"] for x in escolhidos}
    capa = CAPA[dia.weekday()]
    if lojas != {"Shopee"}:
        capa = capa[:3] + ({"Mercado Livre": "no Meli", "Amazon": "na Amazon", "Shein": "na Shein"}.get(lojas.pop(), "pra você")
                           if len(lojas) == 1 else "pra você",)
    feed_ari.gerar(escolhidos, fotos, str(pasta), capa, FINAL[dia.weekday()])
    arquivos = sorted(pasta.glob("F*.png"))
    return arquivos, legenda(tema, kw, escolhidos, sabado=dia.weekday() == 5), hora
