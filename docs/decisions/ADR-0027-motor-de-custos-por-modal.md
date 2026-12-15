# ADR-0027 — Motor de custos por trecho e modal (pacote `geoinfra.costs`)

Data: 15/12/2026. Situação: **ACCEPTED** (plano aprovado pelo responsável em 15/12/2026).
Aplica o [ADR-0023](ADR-0023-harmonizacao-monetaria-e-rotulo-de-origem.md).

## Decisão

1. Custo por trecho em funções puras (`src/geoinfra/costs/`), com **registro de modais**
   (`ModeSpec`: função de custo, parâmetros, domínio, itens não incluídos). Novo modal = nova
   entrada, sem alterar o motor. O Lote 9 (`ttea.py`) fica intacto; um teste reproduz seus
   resultados sem diferença.
2. Parâmetros em `data/assumptions/cost-parameters.json`, cada um com unidade, origem
   (ADR-0023) e referência ABNT. `FL = 1,0`, `FT` padrão, ano-base 2017 de Stolaroff et al.
   (2021) e os itens sem fonte são **HIPÓTESE**.
3. Itens sem fonte (compressão, condicionamento, carga e descarga em hub, terminais) existem
   com valor nulo e saem como "não incluído", nunca zero; o total é parcial enquanto houver
   item não incluído.
4. Fora do domínio de vazão (1.000 a 20.000 t/d): calcula e sinaliza "fora do domínio da
   fonte", sem bloquear. A faixa de 100 a 500 km é das figuras, não limite: só informação.
5. Harmonização: CPI-U (BLS, CUUR0000SA0, média anual) e PTAX anual (BCB SGS 1, média dos
   valores diários), em `data/assumptions/cost-indices.json` com manifesto e SHA-256.
   O valor original acompanha sempre o convertido.
6. **Base alvo padrão = 2024**, não 2025: o BLS não tem o índice de outubro de 2025
   (paralisação do governo, nota X) e não publica média anual completa de 2025. Usa-se o
   último ano completo das duas séries (`last_complete_year`). Editável.
7. Classes de capacidade para o MILP: vazão de projeto em K classes (padrão **K = 6**),
   espaçamento geométrico, custo fixo anualizado por km no **limite superior** da classe
   (comprimento de referência 300 km, HIPÓTESE editável). O erro relativo máximo é
   `(q_sup/q_inf)^A - 1`, independente de FL, FT, L, CRF e O&M; é sempre superestimativa.

## Erro máximo da discretização (vazão 1.000 a 20.000 t/d, espaçamento geométrico)

| Linha | K = 4 | K = 6 | K = 8 |
|---|---|---|---|
| central e baixa (A = 0,35) | 30,0 % | 19,1 % | 14,0 % |
| alta (A = 0,50) | 45,4 % | 28,4 % | 20,6 % |

## Limites

- A média anual de 2025 do CPI-U apareceu em uma única resposta da API do BLS (11 meses) e
  não foi usada. O arquivo de 2005 a 2024 vem da API v1 do BLS: o arquivo plano do BLS
  respondeu 403 e foi registrado como motivo do fallback no manifesto.
- O SGS série 1 foi conferido com o serviço PTAX do BCB (Olinda) em 2005-01-03: 2,6682 nos dois.
- Os valores em USD de 2005 (McCollum e Ogden) e do ano-base 2017 (hipótese) são convertidos por
  deflator americano, não por custo brasileiro. Não são custos de projeto.
