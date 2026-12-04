"""Gera a página "Hoje" (hoje/index.html): o checklist do dia, com o que postar, onde e a que horas.

A página é PÚBLICA (site no GitHub Pages): não mostra comissão nem relatório. Esses ficam no
repositório privado robo-ofertas (links no fim da página, abrem só com o login da Ari).

Rotina: ROTINA abaixo (PROPOSTA, a partir do plano do Instagram; a Ari pode mudar).
Uso:  python stories/gerar_hoje.py
"""
import html
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parent
DESTINO = RAIZ / "hoje" / "index.html"
DADOS = RAIZ / "enviar" / "dados.json"
PRIVADO = "https://github.com/lupinha-ofertas/robo-ofertas/blob/main/saida/"

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
# (horário, o quê, como, link). Dia da semana: 0 = segunda ... 6 = domingo.
TODO_DIA = [
    ("08h às 22h", "📲 Stories", "Todos os stories do pacote, na ordem: o nº 1 é o mais importante.", "/posts/"),
    ("9h · 14h · 20h", "💬 Grupo do WhatsApp", "As mensagens de cada horário, prontas para copiar.", "/enviar/"),
]
POR_DIA = {
    0: [("19h", "🎬 Reel gravado por você", "Mostre um achado que você tem em casa (Trial Reels primeiro, se quiser testar).", None),
        ("—", "📊 Revisão da semana", "Olhe alcance, seguidores e o que mais vendeu; me conte o que mudar.", None)],
    1: [("12h", "🖼️ Carrossel: lista completa", "Os achados da semana em um carrossel, estilo feed-clean.", "/posts/")],
    2: [("19h", "🎬 Reel gravado por você", "Antes e depois, ou 'testei e aprovei'.", None)],
    4: [("19h", "🎬 Reel gravado por você", "Achadinhos até R$ 30 ou um favorito da semana.", None)],
    5: [("12h", "🖼️ Carrossel: comparação", "Comparação de preços ou 'qual escolher'.", "/posts/")],
}


def tarefas(dia):
    return TODO_DIA + POR_DIA.get(dia.weekday(), [])


def montar(dia, produtos):
    e = html.escape
    por_horario = {}
    for p in produtos:
        por_horario.setdefault(p.get("horario") or "Extras", []).append(p)
    itens = []
    for hora, oque, como, link in tarefas(dia):
        botao = f'<a class="ir" href="{link}">Abrir</a>' if link else ""
        extra = ""
        if link == "/posts/" and oque.startswith("📲"):
            extra = f'<p class="det">{len(produtos)} produtos no pacote de hoje.</p>'
        if link == "/enviar/":
            extra = "".join(f'<p class="det">{e(h)}: {len(ps)} mensagens</p>' for h, ps in por_horario.items())
        itens.append(f'<li><label><input type="checkbox"><span class="hora">{e(hora)}</span>'
                     f'<span class="o"><b>{e(oque)}</b><br>{e(como)}{extra}</span></label>{botao}</li>')
    top = "".join(f"<li>{e(p['nome'][:80])} <small>({e(p.get('loja', ''))})</small></li>" for p in produtos[:3])
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Hoje · Lupinha da Ari</title>
<style>
:root{{--coral:#C8435A;--coral-dark:#A9354A;--cream:#FDF3EA;--ink:#4A1F2A}}
*{{box-sizing:border-box;margin:0}}
body{{background:var(--coral);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;padding:24px 16px 48px}}
main{{max-width:640px;margin:0 auto}} header{{color:var(--cream);text-align:center}} h1{{font-size:28px;font-weight:800}}
header p{{opacity:.92;margin-top:6px}} .card{{background:var(--cream);border-radius:18px;padding:16px;margin-top:18px;box-shadow:0 5px 0 var(--coral-dark)}}
h2{{font-size:18px;margin-bottom:10px}} ul{{list-style:none;padding:0}} li{{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid #f0d9d0}}
li:last-child{{border:0}} label{{display:flex;gap:10px;flex:1;align-items:flex-start;cursor:pointer}} input{{width:22px;height:22px;margin-top:2px;accent-color:var(--coral)}}
.hora{{font-weight:800;min-width:86px;font-size:14px}} .o{{font-size:14px;line-height:1.4}} .det{{font-size:13px;color:#7a5560;margin-top:4px}}
.ir{{background:var(--coral);color:var(--cream);text-decoration:none;font-weight:800;padding:8px 14px;border-radius:10px}}
li:has(input:checked) .o{{opacity:.45;text-decoration:line-through}} ol{{padding-left:22px;font-size:14px;line-height:1.5}}
ol li{{display:list-item;font-weight:600}} ol small{{font-weight:400;color:#7a5560}}
.priv a{{color:var(--coral);font-weight:700}}
</style></head><body><main>
<header><h1>☀️ Hoje, {DIAS[dia.weekday()]} {dia:%d/%m}</h1><p>O que postar, onde e a que horas. Marque conforme for fazendo.</p></header>
<section class="card"><h2>✅ Checklist do dia</h2><ul>{"".join(itens)}</ul></section>
<section class="card"><h2>⭐ Prioridade de hoje</h2><p class="det">Se só der tempo para poucos, comece por estes:</p><ol>{top}</ol></section>
<section class="card priv"><h2>🔒 Só para você</h2><p class="det">Abrem com o seu login do GitHub (não aparecem para mais ninguém).</p>
<p style="margin-top:8px"><a href="{PRIVADO}ranking_hoje.md">💰 Ranking de comissões de hoje</a></p>
<p style="margin-top:6px"><a href="{PRIVADO}relatorio_hoje.md">📋 Relatório: o que entrou, o que foi barrado e o que falhou</a></p></section>
<script>
const k='hoje-'+{json.dumps(dia.isoformat())};const s=JSON.parse(localStorage.getItem(k)||'[]');
document.querySelectorAll('input').forEach((c,i)=>{{c.checked=!!s[i];c.onchange=()=>{{s[i]=c.checked;localStorage.setItem(k,JSON.stringify(s));}};}});
</script>
</main></body></html>
"""


def main():
    dados = json.loads(DADOS.read_text(encoding="utf-8")) if DADOS.exists() else {}
    dia = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(montar(dia, dados.get("produtos") or []), encoding="utf-8")
    print(f"Página Hoje: {DESTINO}")


if __name__ == "__main__":
    main()
