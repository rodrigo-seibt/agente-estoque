"""Executa os 3 cenários de teste do projeto e grava as evidências em evidencias/."""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from estoque.config import GEMINI_MODEL
from estoque.grafo import executar_agente

AVISO_LLM_FORA = "modelo está indisponível"


def verificar_1(e: dict) -> bool:
    a = e.get("analise") or {}
    return (
        e.get("caminho") == ["interpretar", "consultar_api", "analisar", "redigir_resposta"]
        and a.get("situacao") == "baixo"
        and a.get("quantidade_atual") == 5
        and a.get("estoque_minimo") == 10
        and "situação=baixo" in e.get("resposta", "")
    )


def verificar_2(e: dict) -> bool:
    r = e.get("resultado_api") or {}
    return (
        e.get("caminho") == ["interpretar", "consultar_api", "tratar_erro"]
        and r.get("ok") is False
        and r.get("erro") == "produto_nao_encontrado"
        and e.get("analise") is None
    )


def verificar_3(e: dict) -> bool:
    resposta = e.get("resposta", "")
    return (
        e.get("caminho") == ["interpretar", "responder_conceitual"]
        and "consultar_api" not in e.get("caminho", [])
        and e.get("intencao") == "conceitual"
        and bool(resposta)
        and AVISO_LLM_FORA not in resposta
    )


CENARIOS = [
    {
        "id": 1,
        "nome": "Análise de estoque",
        "entrada": "Como está o estoque do PRD-001?",
        "esperado": (
            "Consulta a API, identifica 5 un contra mínimo de 10 e classifica como 'baixo'. "
            "Caminho: interpretar -> consultar_api -> analisar -> redigir_resposta."
        ),
        "verificar": verificar_1,
    },
    {
        "id": 2,
        "nome": "Produto inexistente",
        "entrada": "Como está o estoque do PRD-999?",
        "esperado": (
            "A API devolve 404 (produto_nao_encontrado) e o agente informa a ausência sem inventar dados. "
            "Caminho: interpretar -> consultar_api -> tratar_erro."
        ),
        "verificar": verificar_2,
    },
    {
        "id": 3,
        "nome": "Comportamento alternativo (pergunta conceitual)",
        "entrada": "O que é estoque mínimo?",
        "esperado": (
            "Responde o conceito sem consultar a API. "
            "Caminho: interpretar -> responder_conceitual (sem consultar_api)."
        ),
        "verificar": verificar_3,
    },
]


def executar(cenario: dict) -> dict:
    inicio = time.perf_counter()
    try:
        estado = executar_agente(cenario["entrada"])
        erro = None
    except Exception as exc:  # registrar a falha como evidência, sem esconder
        estado, erro = {}, f"{type(exc).__name__}: {exc}"
    duracao = time.perf_counter() - inicio
    passou = erro is None and cenario["verificar"](estado)
    return {"cenario": cenario, "estado": estado, "erro": erro, "duracao": duracao, "passou": passou}


def gerar_markdown(resultados: list, momento: str) -> str:
    linhas = [
        "# Evidências dos cenários de teste",
        "",
        f"- Executado em: {momento}",
        f"- Modelo: `{GEMINI_MODEL}`",
        "- Reprodução: subir a API de estoque (base original) e rodar `python scripts/rodar_cenarios.py`",
        "",
        "## Resumo",
        "",
        "| # | Cenário | Entrada | Resultado |",
        "|---|---|---|---|",
    ]
    for r in resultados:
        c = r["cenario"]
        status = "APROVADO" if r["passou"] else "REPROVADO"
        linhas.append(f"| {c['id']} | {c['nome']} | {c['entrada']} | {status} |")

    for r in resultados:
        c, e = r["cenario"], r["estado"]
        linhas += [
            "",
            f"## Cenário {c['id']}: {c['nome']}",
            "",
            f"**Entrada:** {c['entrada']}",
            "",
            f"**Resultado esperado:** {c['esperado']}",
            "",
            "**Resultado observado:**",
            "",
            f"- Intenção: `{e.get('intencao', '-')}`",
            f"- Caminho: `{' -> '.join(e.get('caminho', []))}`",
            f"- Tempo: {r['duracao']:.1f} s",
        ]
        if r["erro"]:
            linhas.append(f"- Erro de execução: `{r['erro']}`")
        linhas += [
            "",
            "Resposta do agente:",
            "",
            "```text",
            e.get("resposta", "(sem resposta)"),
            "```",
            "",
            f"**Status:** {'APROVADO' if r['passou'] else 'REPROVADO'}",
        ]
    return "\n".join(linhas) + "\n"


if __name__ == "__main__":
    pasta = RAIZ / "evidencias"
    pasta.mkdir(exist_ok=True)
    momento = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    resultados = []
    for cenario in CENARIOS:
        print(f"\n>>> Cenário {cenario['id']}: {cenario['nome']}\n    Entrada: {cenario['entrada']}")
        r = executar(cenario)
        resultados.append(r)
        print(f"    Caminho: {' -> '.join(r['estado'].get('caminho', []))}")
        print(f"    Resposta: {r['estado'].get('resposta', '(sem resposta)')}")
        print(f"    Resultado: {'APROVADO' if r['passou'] else 'REPROVADO'} ({r['duracao']:.1f} s)")

    (pasta / "cenarios.md").write_text(gerar_markdown(resultados, momento), encoding="utf-8")
    bruto = [
        {
            "cenario": r["cenario"]["id"],
            "entrada": r["cenario"]["entrada"],
            "aprovado": r["passou"],
            "duracao_s": round(r["duracao"], 1),
            "estado_final": r["estado"],
            "erro": r["erro"],
        }
        for r in resultados
    ]
    (pasta / "cenarios.json").write_text(
        json.dumps(bruto, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )

    aprovados = sum(r["passou"] for r in resultados)
    print(f"\n{aprovados}/{len(resultados)} cenários aprovados. Evidências em: {pasta}")
    sys.exit(0 if aprovados == len(resultados) else 1)