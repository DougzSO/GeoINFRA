# Lote 10B-0 — evidências para o LP do piloto ES

Data: 13/12/2026. Estado: **`[DONE — EVIDÊNCIAS LEVANTADAS, COM LACUNAS]`**. O
Lote 10B continua `[BLOCKED]`. Nenhum LP foi executado.

Valores e fontes: `data/assumptions/lp-evidence-register.csv`. `checked` =
lido no documento original, com assistência de IA e sem revisão especializada.

## Veredito

**Viável apenas como cenário hipotético.** Há faixas publicadas para captura e
para capacidade de duto, mas faltam taxa de injeção, capacidade por campo e a
emissão de duas das três origens do piloto. Nenhum número permite afirmar fluxo
ou custo real no Espírito Santo.

## 1. Fração capturável

| Setor | Faixa | O que mede |
|---|---|---|
| Unidade de captura (qualquer) | 85–95% | parcela da corrente tratada, não da planta |
| Siderurgia | 19–76,3% | parcela do CO₂ total da planta |
| Papel e celulose | 66,5–74% | parcela do CO₂ total, inclui biogênico |
| Cimento | 37–90% | chaminé única; 90% exige nova caldeira |

As faixas setoriais são estudos de caso nórdicos (IEAGHG, 2019), não medições de
plantas brasileiras. Sem valor coletado para termelétricas (só o da unidade de
captura), óleo e gás, etanol e biomassa.

**Valores da camada (não são emissões observadas; sem ano-base):**

| Origem ou grupo | Valor na camada | Uso |
|---|---|---|
| Cimento (3 plantas) | 1.984 kt | não somar: Mizu e Holcim Serra são moagens, sem oferta |
| Termelétricas fósseis (6) | 794 kt | não conferidas; no máximo hipótese |
| O1 ArcelorMittal Tubarão | 5 kt, inconsistente com o registro | **lacuna** |
| O2 Suzano Aracruz | 0, contradito | **lacuna** |
| O3 João Santos Cachoeiro | 620,53 kt, **não confirmado** como emissão anual da instalação | somente hipótese de cenário |

Oferta **estimada e hipotética** de O3: 230 / 394 / 559 kt/a (620,53 kt tratados
como anuais × 37 / 63,5 / 90%). Os dados do IBAMA para a instalação (130–167 kt
por ano) cobrem combustão, não necessariamente a calcinação.

Para Tubarão, o sumário ResponsibleSteel informa capacidade de 7,5 Mt de aço por
ano e o relatório de 2024 da ArcelorMittal Brasil informa emissões do conjunto
das operações, não por unidade. Não foi feito rateio. Para Aracruz, a página
pública da Suzano não trouxe valor por unidade no conteúdo lido.

## 2. Armazenamento e injeção

- Aquífero salino terrestre (Membro Mucuri): cerca de 0,25 Gt CO₂ teóricos, em
  zona de 630 km², com eficiência de 2% (Amarante et al., 2024). O produto
  630 km² × 170 m × 19,2% × 2% × 600 kg/m³ reproduz o valor.
- **Não é** capacidade dos campos candidatos do piloto, nem taxa de injeção.
- Sem estimativa encontrada por campo depletado. Sem taxa de injeção anual.
- O Atlas Brasileiro não foi aberto (HTTP 403); a classificação de
  prospectividade "média" veio só do resumo da busca (`extracted`).

Consequência: o limite de recebimento do LP não tem fonte. Dividir a capacidade
teórica por uma vida útil não dá injetividade e não foi feito.

## 3. Capacidade de duto novo

| Diâmetro | Capacidade de projeto (Mt/a) |
|---|---|
| 8 pol | 0,54–1,13 |
| 12 pol | 1,13–3,25 |
| 16 pol | 3,25–6,86 |
| 20 pol | 6,86–12,26 |

PCOR Partnership (2011), fase densa a 1200–2700 psi. É estimativa de projeto, sem
cálculo hidráulico nem comprimento de rota. Serve para cenários de capacidade de
arco. Não se aplica a dutos existentes de gás ou óleo.

## 4. Quem revisa os pesos de roteamento

Decisão proposta e implementada: **revisão por perfil, não por nome**, em
`data/assumptions/route-weight-review.csv`.

| Revisão | Perfil | Cobre |
|---|---|---|
| REV-ENV | licenciamento ambiental de obras lineares | UCs, vegetação, água, mangue, cavernas |
| REV-SOC | licenciamento socioterritorial | terras indígenas, quilombos, assentamentos, patrimônio, áreas urbanas, mineração |
| REV-ENG | engenharia de traçado de dutos | relevo, travessias, risco, co-localização |

- O responsável pela pesquisa indica as pessoas; uma mesma pessoa pode cobrir
  mais de um perfil.
- Para mudar o revisor, edite `reviewer_name`. Para aprovar, preencha nome, data,
  `status = approved` e o hash atual de `parameters.json`.
- Se os pesos mudarem, o hash deixa de bater e o teste reprova a aprovação
  antiga.
- Assistente de IA não é revisor. Hoje as três revisões estão `pending`.

## Lacunas que permanecem

1. Emissão anual atribuível por instalação (total, combustão e processo).
2. Taxa de captura para pelotização.
3. Taxa de injeção, capacidade por campo e geometria do destino.
4. Revisão dos pesos de roteamento (três revisões `pending`).
5. Custos em base comparável; o ADR-0009 veda atribuir custo aos corredores sem a
   revisão dos pesos.

O que veio depois: [cenários](pilot-es-lote10b-cenarios.md) e
[busca da segunda fonte](pilot-es-lote10b-segunda-fonte.md). Classificação dos
valores por instalação: `data/assumptions/emitter-emission-classes.csv`.

## Fontes lidas (PDFs não versionados)

| Fonte | SHA-256 |
|---|---|
| IPCC SRCCS, sumário | `e3a5fd716b827c81e0031bd2764d6ed3aa98fed5923976ed04f9b6d479b73bd2` |
| IEAGHG 2019-TR02 | `e3774374c381017833a6d6be774afc4b847f379e2215460adab7bc9d4cef075f` |
| Amarante et al. (2024) | `494e87d9eb060f6038aa11ca069343ff48f0b5308ba6531d97e28d74ec8202b8` |
| PCOR (2011) | `a737a8abfdf4349a8f3a6893e5346077056874c6c41fbf2d77cea3c605042d58` |
| ResponsibleSteel Tubarão | `12763b0e5bec056f1e3b84e27cac09dbe52aa874ef78f224e35d5fb6c1be86ff` |
