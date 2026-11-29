# Evidências dos cenários de teste

- Executado em: 28/11/2026 22:57:38
- Modelo: `gemini-3.5-flash-lite`
- Reprodução: subir a API de estoque (base original) e rodar `python scripts/rodar_cenarios.py`

## Resumo

| # | Cenário | Entrada | Resultado |
|---|---|---|---|
| 1 | Análise de estoque | Como está o estoque do PRD-001? | APROVADO |
| 2 | Produto inexistente | Como está o estoque do PRD-999? | APROVADO |
| 3 | Comportamento alternativo (pergunta conceitual) | O que é estoque mínimo? | APROVADO |

## Cenário 1: Análise de estoque

**Entrada:** Como está o estoque do PRD-001?

**Resultado esperado:** Consulta a API, identifica 5 un contra mínimo de 10 e classifica como 'baixo'. Caminho: interpretar -> consultar_api -> analisar -> redigir_resposta.

**Resultado observado:**

- Intenção: `consulta_produto`
- Caminho: `interpretar -> consultar_api -> analisar -> redigir_resposta`
- Tempo: 14.2 s

Resposta do agente:

```text
O estoque do produto Mouse sem fio (PRD-001) encontra-se atualmente em situação baixa, com 5 un disponíveis, ficando abaixo do estoque mínimo estabelecido de 10 un. Como a situação é classificada como baixa, esta condição exige atenção da equipe. Sugere-se verificar a reposição do item para normalizar os níveis de estoque.

Dados da API: PRD-001 | Mouse sem fio | quantidade_atual=5 un | estoque_minimo=10 | situação=baixo
```

**Status:** APROVADO

## Cenário 2: Produto inexistente

**Entrada:** Como está o estoque do PRD-999?

**Resultado esperado:** A API devolve 404 (produto_nao_encontrado) e o agente informa a ausência sem inventar dados. Caminho: interpretar -> consultar_api -> tratar_erro.

**Resultado observado:**

- Intenção: `consulta_produto`
- Caminho: `interpretar -> consultar_api -> tratar_erro`
- Tempo: 2.6 s

Resposta do agente:

```text
Não encontrei o produto PRD-999 na API de estoque. Confira o código e tente de novo.
```

**Status:** APROVADO

## Cenário 3: Comportamento alternativo (pergunta conceitual)

**Entrada:** O que é estoque mínimo?

**Resultado esperado:** Responde o conceito sem consultar a API. Caminho: interpretar -> responder_conceitual (sem consultar_api).

**Resultado observado:**

- Intenção: `conceitual`
- Caminho: `interpretar -> responder_conceitual`
- Tempo: 3.5 s

Resposta do agente:

```text
O estoque mínimo, também conhecido como estoque de segurança, é a quantidade de reserva que uma empresa mantém para evitar a falta de produtos. Ele serve como uma proteção contra imprevistos, como atrasos de fornecedores ou picos inesperados na demanda dos clientes. Dessa forma, esse nível mínimo garante que as operações continuem funcionando sem interrupções até que um novo pedido seja entregue. É um conceito fundamental para manter o equilíbrio financeiro e a eficiência logística de qualquer negócio. Se fizer sentido, você pode informar um código PRD-XXX para consultar a situação de estoque daquele produto.
```

**Status:** APROVADO
