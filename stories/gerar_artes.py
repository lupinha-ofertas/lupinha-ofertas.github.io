"""Gera o pacote do dia: arte de story de cada achado com foto + o carrossel do feed (terça e sábado).

Uso:
  python stories/gerar_artes.py                 # pacote do dia
  python stories/gerar_artes.py --sem-numero    # sem o nº do achado no rodapé
  python stories/gerar_artes.py --sem-busca     # não busca foto pelo link (só reserva e foto do robô)

Saída em stories/saida/:
  artes/00-story-capa.png  capa dos stories (grade com os produtos do dia)
  artes/NN-story-*.png   1080x1920 no modelo da Ari (stories/story_artes.py), com a caixa do adesivo de link
  feed/F00-capa.png...   carrossel 1080x1350 estilo feed-clean (só terça e sábado; stories/carrossel.py)
  agendar-stories.csv    nº, produto, loja, link, tipo (lista/extra/reserva), horário sugerido (8h-22h),
                         arquivo, a mensagem pronta do WhatsApp e uma frase curta de story
                         (reserva sem foto entra sem arquivo: só link e frase)
  agendar-feed.csv       slides do carrossel (a legenda vai na linha da capa)
  feed.json              o mesmo carrossel (o robô que postava o feed sozinho está desligado)
Produto sem foto (nem reserva, nem do robô, nem pelo link) fica de fora e vai para o resumo.
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

PASTA = Path(__file__).resolve().parent
sys.path.insert(0, str(PASTA))
from lista import ler_produtos  # noqa: E402
from fotos import achar_foto, foto_reserva  # noqa: E402
from carrossel import gerar as gerar_carrossel  # noqa: E402
from story_artes import montar_capa, montar_story  # noqa: E402

SAIDA = PASTA / "saida" / "artes"
SAIDA_FEED = PASTA / "saida" / "feed"
CSV_FEED = PASTA / "saida" / "agendar-feed.csv"
FEED_JSON = PASTA / "saida" / "feed.json"  # lido pelo robô que posta o feed
# Feed: carrossel 2x por semana (stories/carrossel.py), no lugar dos 5 posts por dia (decisão da Ari, 04/12).
MIDIA = "https://raw.githubusercontent.com/lupinha-ofertas/lupinha-ofertas.github.io/{ramo}/"
CSV = PASTA / "saida" / "agendar-stories.csv"
NUMERACAO = PASTA / "saida" / "numeracao.json"  # nº da lista -> nº do achado (a página usa)

def horarios_stories(n: int, inicio: int = 8 * 60, fim: int = 22 * 60) -> list[str]:
    """n horários espalhados entre 8h e 22h."""
    if n <= 1:
        return ["09:00"] * n
    passo = (fim - inicio) / (n - 1)
    return [f"{int(inicio + i * passo) // 60:02d}:{int(inicio + i * passo) % 60:02d}" for i in range(n)]


def frase_story(p: dict) -> str:
    """Frase curta para escrever no story (a reserva tem botão de copiar)."""
    palavras = p["nome"].split()
    nome = " ".join(palavras[:7]).rstrip(" |-–,:;") + ("…" if len(palavras) > 7 else "")
    onde = ("no " if p["loja"] == "Mercado Livre" else "na ") + p["loja"]
    if p["loja"] == "Amazon" or not p.get("preco"):
        return f"Achei {onde}: {nome} 😍 Confere o preço no link!"
    preco = f"R$ {p['preco']}" + (f" ({p['desconto']}% OFF)" if p.get("desconto") else "")
    return f"Achei {onde}: {nome} por {preco} 😍 Toca no link!"


def _csv(caminho: Path, campos: list[str], linhas: list[dict]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig + ";" abre certo no Excel BR
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
        w.writeheader()
        w.writerows(linhas)


def escrever_resumo(stories: list[dict], feed: list[dict], faltando: list) -> None:
    """Resumo no GitHub Actions (ou no terminal, rodando local)."""
    nr = sum(1 for l in stories if l.get("tipo") == "reserva")
    faltando = [(p, m) for p, m in faltando if p.get("tipo") != "reserva"]  # reserva sem foto já está na página
    md = [f"## Posts do dia: {len(stories) - nr} stories + {nr} na reserva + {len(feed)} no feed", "",
          "| nº | Horário | Loja | Produto | Feed? |", "|---|---|---|---|---|"]
    nf = {l["numero"] for l in feed}
    md += [f"| {l['numero']} | {l['horario_sugerido']} | {l['loja']} | {l['produto'][:50]} | {'✅' if l['numero'] in nf else ''} |" for l in stories]
    if faltando:
        md += ["", "### Sem foto (ficaram de fora)",
               "Para entrar, salve a foto com este nome em `stories/fotos-reserva/` (ou preencha a coluna foto no estoque do robô):", "",
               "| nº | Loja | Produto | Salvar como | Link | Motivo |", "|---|---|---|---|---|---|"]
        md += [f"| {p['numero']} | {p['loja']} | {p['nome'][:50]} | `{p['slug']}.jpg` | {p['link']} | {motivo} |" for p, motivo in faltando]
    texto = "\n".join(md) + "\n"
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as f:
            f.write(texto)
    print(texto)


def _navegador(pw):
    try:
        return pw.chromium.launch()
    except Exception:
        return pw.chromium.launch(channel="chrome")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sem-numero", action="store_true", help="tira o nº do achado do rodapé da arte")
    ap.add_argument("--sem-busca", action="store_true", help="usa só fotos-reserva e a foto que veio do robô")
    ap.add_argument("--ramo-midia", default="midia", help="branch onde as imagens ficam públicas (feed.json)")
    args = ap.parse_args()

    produtos = ler_produtos()
    com_foto, faltando = [], []
    for p in produtos:
        foto, origem = (foto_reserva(p), "reserva") if args.sem_busca else achar_foto(p)
        if not foto and args.sem_busca and p.get("foto_url"):
            foto, origem = achar_foto(p)
        if foto:
            com_foto.append({**p, "_foto": foto})
        else:
            faltando.append((p, origem))

    from playwright.sync_api import sync_playwright
    SAIDA.mkdir(parents=True, exist_ok=True)
    SAIDA_FEED.mkdir(parents=True, exist_ok=True)
    hoje_dt = datetime.now(ZoneInfo("America/Sao_Paulo"))
    hoje = hoje_dt.strftime("%d/%m/%Y")
    horas = iter(horarios_stories(sum(1 for p in com_foto if p.get("tipo") != "reserva")))
    stories, feed_linhas, feed_posts = [], [], []
    with sync_playwright() as pw:
        nav = _navegador(pw)
        pag = nav.new_page(viewport={"width": 1080, "height": 1920})
        do_dia = [p for p in com_foto if p.get("tipo") != "reserva"]
        if len(do_dia) >= 2:  # capa: "Achados na Shopee" com a grade dos produtos do dia
            pag.set_content(montar_capa(do_dia), wait_until="networkidle", timeout=30000)
            arq = SAIDA / "00-story-capa.png"
            pag.screenshot(path=str(arq), clip={"x": 0, "y": 0, "width": 1080, "height": 1920})
            stories.append({"data": hoje, "numero": 0, "produto": "Capa dos stories (posta primeiro)", "loja": "",
                            "link_afiliada": "", "tipo": "capa", "horario_sugerido": "antes do 1º",
                            "arquivo": arq.name, "mensagem_whatsapp": "", "frase": ""})
        for i, p in enumerate(com_foto):
            pos = "" if args.sem_numero or p.get("tipo") == "reserva" else f"{p['numero']:02d}/{len(produtos):02d}"
            pag.set_content(montar_story(p, p["_foto"], pos), wait_until="networkidle", timeout=30000)
            arq = SAIDA / f"{p['numero']:02d}-story-{p['slug'][:40]}.png"
            pag.screenshot(path=str(arq), clip={"x": 0, "y": 0, "width": 1080, "height": 1920})
            stories.append({"data": hoje, "numero": p["numero"], "produto": p["nome"], "loja": p["loja"],
                            "link_afiliada": p["link"], "tipo": p.get("tipo", "lista"),
                            "horario_sugerido": "reserva" if p.get("tipo") == "reserva" else next(horas),
                            "arquivo": arq.name, "mensagem_whatsapp": p.get("msg", ""), "frase": frase_story(p)})
        # reserva sem foto também vai para a página (sem arte, com link e frase para copiar)
        for p, _ in faltando:
            if p.get("tipo") == "reserva":
                stories.append({"data": hoje, "numero": p["numero"], "produto": p["nome"], "loja": p["loja"],
                                "link_afiliada": p["link"], "tipo": "reserva", "horario_sugerido": "reserva",
                                "arquivo": "", "mensagem_whatsapp": p.get("msg", ""), "frase": frase_story(p)})
        nav.close()
    for velho in SAIDA_FEED.glob("*"):
        velho.unlink()
    carrossel = gerar_carrossel(com_foto, hoje_dt.date(), SAIDA_FEED)
    if carrossel:
        arquivos, leg, hora = carrossel
        for k, arq in enumerate(arquivos):
            feed_linhas.append({"data": hoje, "numero": k + 1, "produto": "capa" if k == 0 else ("final" if k == len(arquivos) - 1 else f"slide {k}"),
                                "loja": "", "horario": hora, "arquivo": arq.name, "legenda": leg if k == 0 else ""})
        feed_posts.append({"tipo": "carrossel", "imagens": [MIDIA.format(ramo=args.ramo_midia) + f"feed/{a.name}" for a in arquivos],
                           "legenda": leg, "horario": hora})
    _csv(CSV, ["data", "numero", "produto", "loja", "link_afiliada", "tipo", "horario_sugerido", "arquivo", "mensagem_whatsapp", "frase"], stories)
    _csv(CSV_FEED, ["data", "numero", "produto", "loja", "horario", "arquivo", "legenda"], feed_linhas)
    FEED_JSON.write_text(json.dumps({"data": hoje_dt.date().isoformat(), "posts": feed_posts}, ensure_ascii=False, indent=1), encoding="utf-8")
    # mesma numeração em tudo: o nº é o da lista do dia
    NUMERACAO.write_text(json.dumps({str(p["numero"]): p["numero"] for p in produtos}), encoding="utf-8")
    escrever_resumo(stories, feed_linhas, faltando)


if __name__ == "__main__":
    main()
