# ADR-0039 — Origem-destino livre, fase 1: dados nacionais

Data: 20/12/2026. Situação: **ACCEPTED** para as decisões do responsável (1 a 6 abaixo); os produtos são
**dados de triagem, não validados**. Contexto e avaliação: [od-livre.md](../architecture/od-livre.md).

## Contexto

O portal calcula alternativas só nos pilotos (SP e ES). A avaliação de 16/12/2026 mostrou que a busca de
menor custo cabe no navegador (250 000 células em cerca de 70 ms em JavaScript) e que o custo real está nos
dados nacionais. A fase 1 produz esses dados e mede o que pesam. **Não há motor de busca, interface nem
cálculo de custo nacional nesta fase.**

## Decisões do responsável (20/12/2026)

1. Resolução nacional de **1 km**; os pilotos mantêm **500 m**.
2. Distância a terminal ou porto: padrão **100 km**, editável. **HIPÓTESE** (sem fonte). É filtro de
   triagem em linha reta, não conexão.
3. Transbordo: padrão **2 USD/t por transferência**, editável. **LITERATURA** (Stolaroff et al., 2021),
   escopo só de carregamento; descarga, tempo e espera não estão cobertos.
4. Superfície nacional com a mesma função do SP e o preset **W1** (todos os pesos 1,0; declividade linear).
   **HIPÓTESE**: o W1 foi definido para o SP e não foi calibrado para o Brasil.
5. Camadas: SRTM (declividade), IBGE BC250, CNUC, ANTAQ (instalações e VEN), terminais ferroviários (IPR e
   ANTT mirror da Infra S.A.).
6. ANTT e ANTAQ: "CC BY-ND 3.0 na página; derivados publicados por decisão do responsável (ADR-0022);
   suspender se houver objeção". Não é licença.

## Produtos (todos em `site/static/data/od/`, 9,59 MB em 197 arquivos)

| Produto | Conteúdo | Medido |
|---|---|---|
| `surface/` + `surface_index.json` | multiplicador de custo 1 km, blocos 256 × 256, uint8 em gzip; `q = 0` é NoData e `q = 1..254` vale `1 + (q-1)·4/253`; índice com SHA-256 por bloco | 172 de 324 blocos têm terra; 4,57 MB gz (11,27 MB sem compressão); bloco mínimo 155 B, médio 26,5 kB, máximo 49,2 kB; 8 521 793 células de Brasil |
| `graphs/road_*` | grafo rodoviário (nós em extremos e junções, aresta com km e classe, geometria simplificada a 0,0015°) | 77 656 nós, 112 031 arestas, 855 402 km; 4,71 MB gz |
| `graphs/rail_ibge_*` | grafo ferroviário (IBGE BC250) | 196 nós, 229 arestas, 24 059 km; 0,08 MB gz |
| `graphs/waterway_ven_*` | hidrovias VEN 2022 | 81 nós, 91 arestas, 16 798 km; 0,04 MB gz |
| `graphs/terminals.json.gz` | 1 622 itens: 1 179 instalações ANTAQ, 396 terminais ferroviários IPR, 47 terminais de contêiner (Infra S.A., espelho ANTT), com nó rodoviário mais próximo e distância em linha reta | 0,06 MB gz |
| `graphs/sea_matrix.u16.gz` | rede marítima de células de mar a 5 km (120 544 células, faixa de 450 km da costa) e matriz de distância entre 298 portos marítimos (acesso ≤ 30 km à célula de mar) | 0,09 MB gz |
| `data/od/acquisition_manifest.json` | URL, instituição, data de acesso (UTC), bytes e SHA-256 de cada arquivo bruto; falhas e fallback | 2,34 GB brutos |

Grade: Albers equivalente (parâmetros no estilo IBGE, GRS80), 4 608 × 4 608 células; a proj4 está no
índice. Distâncias nessa projeção têm erro de escala que não foi corrigido; as distâncias dos grafos são
geodésicas.

### Função da superfície

`m = 1 + w_apa·apa + w_urban·urban + w_water·water + w_slope·min(slope%/45, 1)` com W1, cada fator sendo a
fração da célula coberta (amostragem 4 × 4), como em `scripts/run_sp1b_experiments.py`. Regra do passo: 8
vizinhos, comprimento × média dos multiplicadores das duas células (`geoinfra.exploratory.step_weights`).

Diferenças em relação ao SP, todas declaradas: (a) **não há cobrança por travessia** de rio, estrada e
ferrovia (k = 0,5 no W1), que exige camadas de eventos; (b) urbano é "área densamente edificada" do BC250,
não as Áreas Urbanizadas 2022 usadas no SP; (c) só a categoria APA do CNUC entra (as demais unidades cobrem
13,9 % das células e não pesam no W1, como no piloto); (d) o MDE é o SRTM v4.1 do CIAT (3", com vazios
preenchidos), não os tiles AWS do SP; a declividade é a média de um em cada dois pixels por célula;
(e) 123 694 células do domínio (1,45 %) ficam sem pixel SRTM e recebem declividade 0, como `nan_to_num` no SP.
Multiplicador médio no Brasil: 1,225; declividade média 6,6 %.

### Grafos: o que significa conexo

Um nó é uma ponta de linha ou um vértice com coordenada idêntica em duas ou mais linhas da fonte (1e-6°,
cerca de 0,1 m). **Nada se liga por proximidade.** Nós de grau 2 com a mesma classe são fundidos. Só o maior
componente é publicado; o restante fica registrado.

| Grafo | Componentes | Nós fora do maior | km fora do maior |
|---|---|---|---|
| Rodoviário (124 687 trechos; 162 excluídos por abandonado, planejado, destruído ou não operacional) | 194 | **2,52 %** | 2,93 % |
| Ferroviário IBGE (500 trechos) | 20 | 53,3 % (nós curtos de pátio e ramais) | 11,1 % |
| Hidroviário VEN (tolerância numérica de 1 m, ver abaixo) | 8 | 24,3 % | 15,6 % |
| Ferroviário ANTT (avaliado, **não publicado**) | 154 | 81,5 % | 98,5 % |

A malha ANTT (shapefile mar/2026, sem arquivo de CRS; coordenadas em graus tomadas como EPSG:4674,
**HIPÓTESE**) vem em segmentos de estaca a estaca com lacunas: o maior componente tem 461 km de 30 773 km.
Não é roteável sem inferir ligações, o que o projeto proíbe; por isso o grafo ferroviário publicado é o do
IBGE. A ANTT continua como fonte dos terminais (espelho Infra S.A.). A VEN e a ANTT usam tolerância de 1 m
entre vértices (ruído de digitalização, 85 % das pontas ANTT coincidem a 0,1 m); o BC250 usa igualdade.

Verificação independente: no grafo rodoviário, SP–Brasília dá 1 010 km e SP–Rio 437 km; na superfície, o
menor custo SP–Brasília dá 1 105 km-equivalentes para 874 km em linha reta.

### Rede marítima

Célula de mar = centro fora de qualquer país do BC250 (15 países), a até 450 km do Brasil. Cada porto vai à
célula mais próxima do maior componente de mar; só entram portos a até 30 km (298 de 1 179; o resto fica a mais de 30 km do mar, fluvial ou interior, sem checagem porto a porto). A matriz soma passos de 5 km e **não inclui** o acesso (`sea_access_km` por porto). É distância,
não rota nem calado.

## Custo de gerar (uma máquina, Windows 10)

Aquisição 590,5 s (2,34 GB; SRTM 53 tiles, em paralelo); declividade 193 s; superfície 219 s (o polígono do
Brasil sozinho, 93 s); grafos, terminais e rede marítima 33 s. Total de cerca de 17 min.

## O que ficou fora do Git e como regenerar

| Fora do Git | Tamanho | Como regenerar |
|---|---|---|
| `data/raw/od/` (brutos, imutáveis) | 2,34 GB | `python scripts/fetch_od_national.py` |
| `data/interim/od/` (BC250 extraído, grades de declividade, `surface_q.npy`) | cerca de 1,6 GB | `build_od_slope.py`, depois `build_od_surface.py` e `build_od_graphs.py` (o BC250 é extraído do ZIP bruto) |
| Pátios ferroviários Infra S.A. (2 110 pontos; baixados, **não usados**) | 0,7 MB | idem; seriam candidatos a terminal |

O limite do repositório não foi definido no projeto (decisão 11 do od-livre.md); usei, como orçamento de
trabalho, 25 MB para os produtos OD (usados: 9,6 MB). Os brutos ficaram em `data/raw/od/`, ignorado pelo
Git, e não em `*_data`.

## Consequências e pontos abertos

- Todo resultado nacional é triagem em 1 km e não se compara célula a célula com os pilotos de 500 m.
- **SRTM v4.1 do CIAT**: o `readme.txt` do pacote proíbe "revenda comercial, não livre, ou redistribuição"
  sem permissão e pede citação. O produto publicado é um derivado agregado (declividade média de 1 km
  dentro de um multiplicador), não o MDE, mas a leitura é do responsável. Substituta liberada: SRTM USGS/NASA
  (domínio público), por exemplo os tiles AWS já usados no SP.
- Ainda não existem: motor de busca no navegador, projeção Albers em JavaScript, terminais elegíveis,
  evidência de que cada terminal manuseia CO₂, margem de janela, orçamento de hospedagem (itens 2, 6, 11 e 12
  do od-livre.md). O transbordo de 2 USD/t não inclui tempo.
- Falta validar a superfície (comparação com a de 500 m do SP) e acrescentar as cobranças por travessia.
- Tabela de licenças por camada: METHODOLOGY E.1.1. Resumo: BRIEFING.
