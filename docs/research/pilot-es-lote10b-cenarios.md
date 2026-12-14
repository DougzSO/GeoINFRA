# Lote 10B — cenários candidatos (preparação)

Data: 13/12/2026. Estado: **entradas A1–A5 aprovadas; cenário preparado**. O LP
do Lote 10B continua `[BLOCKED]` (A6). Nenhum LP foi executado e nenhum custo foi
calculado. Os 54 cenários anteriores à aprovação estão preservados em
`data/lp/es_candidate/v1-54/` e permanecem idênticos dentro dos 72 atuais.

São **cenários de planejamento** sobre uma rede candidata hipotética. Não
representam infraestrutura existente, capacidade de injeção nem viabilidade de
engenharia.

Arquivos em `data/lp/es_candidate/`, gerados por `scripts/build_lp_scenarios.py`
a partir de `assumptions.json` (editável).

## Emissores e ofertas

| ID | Emissor | Setor | Valor na camada (não confirmado) | Oferta estimada, hipotética (baixa / central / alta) |
|---|---|---|---|---|
| O1 | ArcelorMittal Tubarão | siderurgia | 5,3 kt, inconsistente | **sem oferta** |
| O2 | Suzano Aracruz | celulose | 0, contradito | **sem oferta** |
| O3 | João Santos Cachoeiro | cimento | 620,53 kt, período não informado | 229,6 / 394,0 / 558,5 kt (supostos anuais) |
| C1 | Lafarge Holcim Serra | cimento (moagem) | 681,85 kt | **sem oferta** |
| C2 | Mizu Vitória | cimento (moagem) | 681,85 kt | **sem oferta** |

Faixas (IEAGHG 2019-TR02): cimento 37 / 63,5 / 90%; siderurgia 19 / 47,65 /
76,3%; celulose 66,5 / 70,25 / 74%. **Os valores centrais são pontos médios
calculados, não publicados.** São casos nórdicos; no cimento, 37% usa só calor
residual e 90% exige nova caldeira, em chaminé única de forno.

### Conferência das cimenteiras

- Os três registros da camada 2 têm nomes e coordenadas distintos (Lafarge e
  Mizu a cerca de 8 km); não há duplicidade de registro. A camada de emissões não
  foi somada à de unidades emissoras. As coordenadas são as da camada; não foram
  conferidas contra endereço ou imagem.
- **Mizu** (parecer do IEMA, 2018) e **Holcim Serra** (A Gazeta, 2021) são
  descritas como moagem. Sem forno de clínquer, a faixa de captura de cimento
  não se aplica, e 682 kt não é compatível com essa atividade. Os dois valores são
  idênticos, o que sugere atribuição, não medição (hipótese não verificada).
- A ausência de forno de clínquer **não** significa ausência de emissões nessas
  duas instalações; significa que a faixa de captura de cimento não se aplica.

### João Santos: o que está e o que não está confirmado

| Aspecto | Situação |
|---|---|
| Identidade | confirmada: Itabira Agro Industrial S/A, CNPJ 27.175.959/0001-14, Cachoeiro (RAPP/IBAMA) |
| Setor e processo | forno de 2.000 t/d de farinha (artigo UFES, 2013); carvão mineral declarado em 2021–2025 |
| Operação | há consumo de combustível declarado até 2025; produção de clínquer não verificada |
| CO₂ declarado (só combustão) | 152 / 150 / 130 / 136 / 167 kt em 2021–2025 |
| Unidade dos 620,53 | kt, apenas pelo nome do campo `CO2_kt_`; CO₂ ou CO₂e não informado |
| Natureza dos 620,53 | não informada (processo, combustão ou total); rótulo `ClimateTrace_2023` não reproduzido |
| Ano-base | **não informado**; a anualização é hipótese do cenário |

O RAPP não inclui o CO₂ de calcinação, parcela relevante no cimento. Por isso ele
não confirma nem refuta os 620,53 kt. A faixa IEAGHG (chaminé de forno, processo
mais combustível) corresponde ao **tipo** de processo, mas não está demonstrado
que os 620,53 kt sejam a emissão dessa chaminé, nem que as condições do caso
nórdico (calor residual, nova caldeira) valham para esta planta.
- Os três valores têm rótulo `ClimateTrace_2023`, que a auditoria anterior não
  reproduziu (E06), e `E1 = 0`. A unidade kt vem só do nome do campo `CO2_kt_`.

### Base anual (hipótese separada)

As matrizes de fluxo **assumem** que o valor é anual (`annual_basis_assumed`):
229,6 / 394,0 / 558,5 kt/a. Sem essa hipótese não há comparação com capacidades
em Mt/a. Não é emissão anual confirmada.

### Classes de valor

| Classe | João Santos |
|---|---|
| Emissão total observada | desconhecida |
| Emissão de combustão (declarada) | 130–167 kt/a, 2021–2025 |
| Emissão de processo (calcinação) | desconhecida |
| Oferta capturável estimada | 230 / 394 / 559 kt/a, só hipótese |
| Hipótese de anualização | 620,53 kt tratados como anuais (A1) |
| Parâmetro desconhecido | ano-base, CO₂ ou CO₂e, produção de clínquer |

Todas as instalações: `data/assumptions/emitter-emission-classes.csv`. Os 72
cenários aprovados estão preservados em `data/lp/es_candidate/v2-72/`.

## Destino e limites de recebimento

| Item | Valor |
|---|---|
| Destino | aquífero salino Mucuri, candidato regional (Amarante et al., 2024) |
| Potencial | 0,25 Gt CO₂ **teóricos regionais**; não é capacidade de campo nem taxa anual |
| Geometria | nenhuma no repositório |
| Limite de recebimento | 25 / 50 / 100% da oferta do cenário — **limite artificial de sensibilidade** |

| Captura | 25% | 50% | 100% |
|---|---:|---:|---:|
| baixa | 57,4 | 114,8 | 229,6 |
| central | 98,5 | 197,0 | 394,0 |
| alta | 139,6 | 279,2 | 558,5 |

(kt/a)

Esses limites não têm equivalência com capacidade geológica nem com injetividade
do Mucuri.

## Arco lógico (A4)

`logical_arcs.csv`: João Santos → Mucuri, **hipotético**. Sem geometria,
distância, corredor, extensão de duto ou custo. A conexão física não foi
demonstrada.

## Capacidades candidatas de duto

| Diâmetro | Baixa | Alta (Mt/a) |
|---|---:|---:|
| 6 pol | 0,19 | 0,54 |
| 8 pol | 0,54 | 1,13 |
| 12 pol | 1,13 | 3,25 |
| 16 pol | 3,25 | 6,86 |

PCOR Partnership (2011; tabela atribuída ao MIT, 2009), EUA, fase densa a
1200–2700 psi. Estimativa de projeto, sem hidráulica, comprimento, relevo ou
composição; o documento não define se "t" é métrica em toda a publicação. Não é
capacidade projetada nem aprovada para corredores do Espírito Santo.

## Combinações e análise de fluxo

72 combinações (3 capturas × 3 recebimentos × 4 diâmetros × 2 limites de
capacidade) em `scenarios.csv`. O entregável é o menor entre oferta, recebimento
e capacidade: conta aritmética, não LP.

| Conjunto | Captura | Recebimento | Entregável (kt/a) | Limita |
|---|---|---|---:|---|
| baixo | 37% | 25% | 57,4 | recebimento |
| central | 63,5% | 50% | 197,0 | recebimento (6 pol no limite baixo: 190,0, o duto) |
| alto | 90% | 100% | 558,5 | oferta e recebimento (8 pol ou mais no limite alto) |

- Limitante: recebimento em 46 combinações, oferta e recebimento em 19, duto em 7
  (seis com 6 pol, uma com 8 pol no limite baixo).
- A captura alta, **0,559 Mt/a**, supera ligeiramente o limite superior indicativo
  de 6 pol (0,54 Mt/a) e fica na faixa de 8 pol (0,54–1,13). Com 6 pol e
  recebimento de 100%, 18,5 kt/a não são entregues no limite alto.
- Diâmetros de 12 e 16 pol são folgados para uma única origem. Nenhum valor é
  dimensionamento real.

## Diagrama da rede candidata

```mermaid
flowchart LR
  O1["O1 ArcelorMittal<br/>sem oferta"]
  O2["O2 Suzano Aracruz<br/>sem oferta"]
  O3["O3 João Santos<br/>229,6 a 558,5 kt/a (assumido)"]
  C1["C1 Holcim Serra<br/>moagem, sem oferta"]
  C2["C2 Mizu Vitória<br/>moagem, sem oferta"]
  D1["D1 campo terrestre candidato"]
  D2["D2 UTGC Cacimbas"]
  M["Mucuri (regional)<br/>sem geometria"]
  O1 -. corredores hipotéticos .-> D1 & D2
  O2 -. corredores hipotéticos .-> D1 & D2
  O3 -. corredores hipotéticos 191 a 302 km .-> D1 & D2
  D1 -. ligação não estabelecida .-> M
  D2 -. ligação não estabelecida .-> M
  O3 == "arco lógico hipotético: 6, 8, 12 ou 16 pol" ==> M
```

Todas as linhas são hipotéticas. C1 e C2 não têm corredor; a proximidade com O1
não foi tratada como conexão.

## Custo e otimização econômica: pendentes

| Condição | Situação (`corridor_domain.csv`) |
|---|---|
| Comprimento 100–500 km | atendida nos 12 corredores de O3 (191–302 km) |
| Vazão 1.000–20.000 t/d (fator de capacidade 0,8) | central (1.349) e alta (1.913) dentro; **baixa (786) fora** |
| Corredor chega ao destino | não estabelecido |
| Pesos de roteamento revisados (ADR-0009, item 5) | não: três revisões `pending` |
| Parâmetros para o Brasil | não há |

Nenhum custo foi aplicado. Com uma única origem quantificada e um único destino,
não há escolha que um LP econômico precise fazer.

## Requisitos não atendidos

1. Período e proveniência dos 620,53 kt; operação atual da planta.
2. Oferta de O1 e O2.
3. Taxa de injeção e geometria do destino Mucuri.
4. Corredor até Mucuri.
5. Revisão dos pesos de roteamento.
6. Custos comparáveis.

## Decisões registradas (13/12/2026)

| # | Decisão |
|---|---|
| A1 | 620,53 kt como base anual exclusivamente hipotética; dado do IPR inalterado |
| A2 | Mizu e Holcim Serra sem oferta, sem concluir que não emitem |
| A3 | 25 / 50 / 100% como limites artificiais de recebimento |
| A4 | João Santos → Mucuri só como arco lógico |
| A5 | 6, 8, 12 e 16 pol com as faixas do PCOR |
| A6 | LP não executado: sem decisão de alocação ou rota com uma fonte, um destino e um arco |

Segunda fonte: [investigação](pilot-es-lote10b-segunda-fonte.md).

## Fontes novas (PDFs e páginas não versionados)

| Fonte | SHA-256 do arquivo lido |
|---|---|
| IEMA-ES, parecer Cimentos Mizu (2018) | `f971bce676657f9f52d300d0eff5355ae868000bec6240c54de64c066a4b3660` |
| A Gazeta, venda da LafargeHolcim (2021) | `c7065577c8474adce26ce1cc7c902182a0c9c194c0614bd1c1ac47f546371ee3` |
| Rodrigues et al., Cerâmica 59 (2013) | `f393fa16189257874a33d090813b3577d6e298644949eb6b44beb11290e78e18` |
