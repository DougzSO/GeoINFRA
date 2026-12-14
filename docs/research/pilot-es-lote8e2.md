# Lote 8E-2 — aplicação da VMBE e nova versão dos corredores

Data: 14/12/2026. Metodologia: [`vmbe.md`](../modeling/vmbe.md) (0.2). Relatório
anterior, preservado: [`pilot-es-lote8e.md`](pilot-es-lote8e.md).

**Resultado central:** pelo critério 90%/90%, nenhum dos seis pares é estável, nem
a 250 m nem a 500 m. Os corredores da versão 8E são **alternativas
exploratórias**; nenhuma localização é preferencial, e nenhum é declarado viável
técnica, ambiental ou juridicamente. Nenhum custo foi calculado. O portal público
foi republicado em 14/12/2026, depois deste fechamento, com a APP do CAR (§9).

## 1. Critério planície

### 1.1. O que a camada é

- **Origem:** SGB/CPRM, unidades geológico-ambientais do ES, atributo de relevo
  `COD_REL` (registro `SGBGEO` em
  [`vmbe-sources.csv`](../../data/assumptions/vmbe-sources.csv)).
- **Significado:** compartimento de **relevo de acumulação**. Não é mapa de
  inundação, de solo mole nem de lençol raso.

| Unidade | Descrição | Polígonos | Situação na 8E |
|---|---|---:|---|
| R1a | várzeas (planície aluvial) | 131 | mantida |
| R1d, R1d1, R1d2 | flúvio-marinha, mangue, argila lagunar | 63 (R1d) | mantida |
| R1e | planície marinha, restinga arenosa (amplitude de 2 a 20 m) | 53 | retirada |

- **Qualidade:** cartografia regional. O relatório de geodiversidade do estado
  (SGB, 2014, 123 MB, [registro](https://rigeo.sgb.gov.br/handle/doc/15426)) não
  foi baixado nem lido.

### 1.2. Sobreposição conceitual (malha de 250 m)

A planície original ocupa 3.664 km², 7,9% do domínio.

| Outra classe | Parte dessa classe que está em planície |
|---|---:|
| mangue | 90,2% |
| restinga e campo | 58,4% |
| brejo | 54% |
| travessia grande | 23,3% |
| urbana densa | 21,3% |
| massa d'água | 20,5% |
| uso desconhecido | 12% |
| setor de risco | 9,4% |
| declividade de 8 a 15% | 2% |
| escarpa | 0% |

No sentido inverso: 18,2% das células de planície têm brejo, 13,2% vegetação
nativa e 12,9% travessia pequena. Há sobreposição relevante com mangue, restinga e
brejo, já penalizados por si. A APP não é uma camada da superfície de custo
(consulta apenas ao longo dos traçados), então não há dupla contagem com ela.

### 1.3. Fundamentação

A única fonte técnica específica lida é o alerta **PHMSA ADB-2019-01** (84 FR
14715, 11/04/2019): inundação e erosão fluvial ameaçam dutos, sobretudo em
travessias de rios, nos EUA. Vale **por analogia**, para várzeas. Não fixa peso,
não trata de área plana e pode ter sido superado por aviso de 2022, não obtido
(HTTP 403). Nenhum critério brasileiro foi encontrado.

### 1.4. Formulações comparadas (250 m, penalidade 1,5 por célula)

Comprimento em km e, entre parênteses, fração do traçado a até 1 km do `S_ref`
da 8E. Travessias por evento em todas as colunas.

| Par | `S_ref` (R1a + R1d) | 1. Atual (R1 inteira) | 2. Zero (diagnóstico) | 4a. Só inundação (R1a) | 4b. Só flúvio-marinha (R1d) |
|---|---:|---:|---:|---:|---:|
| O1-D1 | 110,1 | 113,8 (0,68) | 110,8 (0,73) | 111,9 (0,79) | 110,1 (1,00) |
| O1-D2 | 131,7 | 134,0 (0,55) | 132,6 (0,70) | 133,8 (0,80) | 131,7 (1,00) |
| O2-D1 | 47,3 | 47,0 (1,00) | 47,0 (1,00) | 47,0 (1,00) | 47,3 (1,00) |
| O2-D2 | 68,9 | 77,1 (0,18) | 68,9 (0,86) | 68,8 (0,96) | 68,9 (1,00) |
| O3-D1 | 252,8 | 256,5 (0,86) | 255,9 (0,78) | 254,5 (0,85) | 254,6 (0,91) |
| O3-D2 | 274,4 | 276,7 (0,78) | 277,7 (0,76) | 276,3 (0,85) | 276,1 (0,91) |

### 1.5. Decisão adotada em `S_ref`

- **Formulação 3:** peso 1,5 **mantido**, área restrita a R1a e R1d. A restinga
  arenosa sai porque o mecanismo que justifica o critério (inundação, erosão,
  sedimentos moles) não está demonstrado nela, e o terreno plano, por si, não
  recebe preferência nem penalidade.
- **Separação em dois critérios:** não adotada. Testada, mas não há base para
  pesos diferentes, e com o mesmo peso a união equivale à soma.
- **Zero:** apenas diagnóstico.
- A retirada da R1e tem efeito forte: em O2-D2, incluí-la desvia o traçado (só
  18% preservado).
- No teste individual da 8E, `planicie` deixou de ser o peso dominante: 4 de 12
  combinações abaixo de 90%, mínimo de 0,84 e até 3% de comprimento (na 8E-1:
  10 de 12, 0,22 e 45%).

A situação passa de *hipótese* a **parcial**. O peso continua hipótese não
calibrada.

## 2. Correções antes da regeneração

### 2.1. Cavernas

- O **Decreto 10.935/2022** (art. 12) revogou formalmente o Decreto 99.556/1990.
- Na **ADPF 935**, a cautelar de janeiro de 2022, referendada em plenário em
  26/04/2024, suspendeu o **art. 4º, I a IV, e o art. 6º** do Decreto
  10.935/2022 e restaurou os efeitos **apenas do art. 3º** do Decreto
  99.556/1990 (redação do Decreto 6.640/2008). O decreto antigo não voltou
  integralmente a vigorar.
- **Mérito: pendente, até onde foi possível verificar.** O STF recusou o acesso
  automatizado; a informação vem de resumos de terceiros
  ([Trilhante](https://informativos.trilhante.com.br/julgados/stf-adpf-935-mc-ref-df),
  [Migalhas](https://www.migalhas.com.br/quentes/406291)), e um trecho de uma
  delas sugere julgamento de mérito não confirmado. Precisa de conferência
  jurídica.
- Efeito no modelo: bloqueio mantido, como escolha de triagem.

### 2.2. RPPN

Pela Lei 9.985/2000, a RPPN é unidade de **uso sustentável** (art. 14, VII),
embora o art. 21, § 2º só permita pesquisa e visitação. Ganhou classe própria
(`rppn`, grupo B); `uc_exclusao` ficou só com parque, reserva biológica e estação
ecológica (art. 7º, § 1º). Em `S_ref` continua bloqueada, por escolha de triagem.
Com penalidade 30 no lugar do bloqueio (`S_rppn`), nenhum traçado muda.

### 2.3. Travessias

- **Antes:** penalidade por célula marcada como drenagem, o que somava várias
  vezes um mesmo curso d'água e dependia da malha.
- **Agora:** cada passo entre centros de células vizinhas que corta uma drenagem é
  **um evento**, da maior classe cortada. Custo = peso × (250 / célula) × média
  dos fatores de co-localização das duas células. Pesos 1, 2,5 e 6 mantidos.
- **Atributos:** quantidade por classe (ordem de Strahler e drenagem do IBGE) e
  extensão sobre massa d'água (`km_water`). Largura, leito, margens e método
  construtivo não estão nos dados, então **complexidade não é distinguida**.
- **Resolução:** as contagens ainda dependem da malha (`S_ref`, O1-D1: 25/3/0 a
  250 m e 28/4/0 a 500 m), em parte porque o traçado também muda. Um rio
  sinuoso pode ser contado mais de uma vez.

### 2.4. Distâncias legais

- Os 5 km deixaram de classificar corredores de modal indefinido. A distância a
  terra indígena e quilombo é informada. A regra antiga (`classify`) fica só para
  reproduzir a 8C.
- Só em `S_duto` o entorno de 5 km de terra indígena ou quilombo titulado recebe
  penalidade 30, e são listados os gatilhos do art. 43 da Lei 15.190/2025. Gatilho
  é manifestação de autoridade, não proibição. Bens culturais não são publicados
  por corredor. Não há quilombo titulado nas camadas do ES.
- A **Portaria Interministerial 60/2015** vale para a manifestação de FUNAI,
  Fundação Palmares, IPHAN e Saúde no licenciamento **federal**. Os 3 km são
  comparação, não norma geral.

## 3. Pesos: mantidos, alterados e retirados

| Item | Peso | O que mudou | Evidência |
|---|---|---|---|
| `planicie` | 1,5 mantido | área sem R1e | §1 |
| três travessias | 1 / 2,5 / 6 mantidos | cobrança por evento | §2.3 |
| `rppn` | bloqueio mantido | classe separada | Lei 9.985/2000 |
| `caverna` | bloqueio mantido | fundamento corrigido | §2.1 |
| `entorno_ti_quilombola` | 30 | só no cenário de duto | Lei 15.190/2025, art. 43 |
| demais | mantidos | nenhum | — |

Nenhum peso numérico foi criado ou retirado do cenário de referência; o 30 de
`S_duto` e o de `S_rppn` são o valor de penalidade alta já usado em `S_perm`.
Os pesos anteriores ficam em
[`parameters.json`](../../data/networks/pilot_es_hypothetical/parameters.json),
inalterado.

**Contagem:** a matriz aprovada (0.1) tem **35 itens**. A separação da RPPN leva a
8E a **36**. A cópia da 0.1 está em
[`vmbe-v0.1/`](../../data/assumptions/vmbe-v0.1/). Situação na 0.2: fundamentado
12, parcial 17, hipótese 6, lacuna 1.

## 4. Cenários

Parâmetros em
[`v8E/parameters.json`](../../data/networks/pilot_es_hypothetical/v8E/parameters.json).
Resultados a 250 m contra o `S_ref` da 8E.

| Cenário | Definição | Variação de comprimento | Referência preservada (até 1 km) |
|---|---|---|---|
| `S_ref` | pesos anteriores, com as correções | — | — |
| `S_soc` | assentamento e áreas urbanas ×3 | 0 a +1% | 96 a 100% |
| `S_eng` | relevo, risco e travessias ×3 | +4 a +6% | 72 a 86% |
| `S_amb` | pesos do `S_amb` histórico | −0,5 a +1% | 75 a 100% |
| `S_igual` | todas as penalidades = 4 | −11 a +1% | 54 a 78% |
| `S_sem_desconhecido` | uso desconhecido = 0 | 0 | 100% |
| `S_rppn` | RPPN penalizada | 0 | 100% |
| `S_duto` | entorno de 5 km penalizado | +6 a +19% | 12 a 80% |
| `S_coloc` | preferência por faixas existentes | +1 a +4% | 61 a 100% |
| `S_perm` | grupo B vira penalidade 30 | 0 | 100% |
| `S_dist` | sem penalidades | −17 a −24% | 8 a 71% |

`S_sem_desconhecido` é um teste sem informação: só 4.022 células (0,54% do
domínio) são de uso desconhecido, 80% na borda, e nenhum traçado passa por elas.

No cenário de duto persistem gatilhos: em O2 há terra indígena a até 5 km (cerca
de 1,8 km do traçado) e em O3, UC ou zona de amortecimento. A penalidade não os
elimina.

## 5. Sensibilidade e estabilidade

Multiplicadores de 0,5× a 2× sobre os pesos contínuos; bloqueios e parâmetros
legais não variam. Semente 20261214. Script:
[`vmbe_v8e.py`](../../scripts/vmbe_v8e.py). Saídas em
`data/networks/pilot_es_hypothetical/vmbe/v8E/`.

Origens: O1 ArcelorMittal Tubarão, O2 Suzano Aracruz, O3 João Santos Cachoeiro.
Destinos: D1 campo terrestre candidato, D2 UTGC Cacimbas (porta hipotética).

### 5.1. Teste conjunto, 250 m, 200 rodadas

"Novo" = fração do traçado sorteado a até 1 km do `S_ref`; "ref." = fração do
`S_ref` a até 1 km do traçado sorteado. Limiares pelo menor dos dois.

| Par | km p05 / p50 / p95 | Novo p05 / p50 / p95 | Ref. p05 / p50 / p95 | ≥ 80% | ≥ 90% | ≥ 95% | Estável |
|---|---|---|---|---:|---:|---:|---|
| O1-D1 | 108,8 / 110,3 / 112,3 | 0,77 / 0,95 / 1,00 | 0,77 / 0,96 / 1,00 | 92% | 74% | 53% | não |
| O1-D2 | 130,8 / 132,3 / 135,4 | 0,80 / 0,92 / 1,00 | 0,81 / 0,93 / 1,00 | 93% | 55% | 41% | não |
| O2-D1 | 46,6 / 47,5 / 49,0 | 0,80 / 0,96 / 1,00 | 0,82 / 0,96 / 1,00 | 95% | 77% | 58% | não |
| O2-D2 | 68,4 / 69,4 / 71,9 | 0,71 / 0,95 / 1,00 | 0,73 / 0,96 / 1,00 | 82% | 58% | 48% | não |
| O3-D1 | 246,5 / 252,6 / 258,0 | 0,61 / 0,84 / 0,97 | 0,60 / 0,84 / 0,98 | 60% | 22% | 11% | não |
| O3-D2 | 268,2 / 274,7 / 280,6 | 0,62 / 0,83 / 0,96 | 0,63 / 0,83 / 0,97 | 59% | 19% | 8% | não |

A 500 m, as parcelas com ≥ 90% são: 78%, 63%, 85%, 61%, 22% e 22%. Nenhuma
chega a 90%. Na 8E-1 (método anterior) iam de 5% a 29%: a melhora vem das
correções de planície e travessias, **não** de calibração.

### 5.2. Teste individual

Combinações (2 multiplicadores × 6 pares) abaixo de 90%: `zona_amortecimento`,
`planicie` e `declividade_15_30` (4 de 12); `uc_apa` e `declividade_30_47` (3);
`vegetacao_nativa` e `declividade_8_15` (2); três outros (1). Menor fração: 0,74.
Maior variação de comprimento: 3,4%.

### 5.3. Frequência de uso das células do `S_ref`

| Par | usadas em ≥ 50% | ≥ 80% | ≥ 90% | ≥ 95% |
|---|---:|---:|---:|---:|
| O1-D1 | 91% | 74% | 64% | 43% |
| O1-D2 | 92% | 75% | 61% | 44% |
| O2-D1 | 78% | 67% | 66% | 66% |
| O2-D2 | 84% | 69% | 61% | 61% |
| O3-D1 | 74% | 41% | 31% | 22% |
| O3-D2 | 75% | 44% | 32% | 24% |

### 5.4. Resolução (`S_ref`, 500 m contra 250 m)

Comprimento de −1,6% a +4,9% (na 8C: −11% a +43%). Proximidade entre os dois
traçados: 65 a 94%. O comprimento ficou pouco sensível; a localização, não.

### 5.5. Estáveis, sensíveis e conflitantes

- **Estáveis:** nenhum.
- **Sensíveis, com trechos recorrentes:** O1-D1, O1-D2, O2-D1 e O2-D2 (mediana
  de 92 a 96%, cauda de 71 a 80%).
- **Muito sensíveis:** O3-D1 e O3-D2.
- **Condicionantes persistentes** (≥ 90% das rodadas, presentes no `S_ref`):

| Par | Condicionantes |
|---|---|
| todos | planície, travessias pequenas e médias, urbana densa, mata em regeneração |
| O1-D1 | declividade de 8 a 30% |
| O1-D2 | declividade de 8 a 30%, travessia grande, massa d'água, mata nativa |
| O2-D2 | travessia grande, massa d'água, mata nativa |
| O3-D1 | declividade de 8 a 30%, travessia grande, concessão mineral |
| O3-D2 | declividade de 8 a 30%, travessia grande, massa d'água, concessão mineral, mata nativa |

"Persistente" significa que mudar os pesos não evita o condicionante, não que ele
inviabilize o corredor.

**A alternativa mais curta não é a melhor:** `S_dist` é de 17 a 24% mais curta
porque ignora todas as penalidades (mantém só os bloqueios).

## 6. Versão 8E dos corredores

66 traçados (11 cenários × 6 pares) em
[`v8E/corridors.csv`](../../data/networks/pilot_es_hypothetical/v8E/corridors.csv),
todos `HYPOTHETICAL` e `REQUIRES_ASSESSMENT`. As versões 8B, 8C e 8D foram
verificadas por SHA-256 antes da geração e preservadas
([`v8E/manifest.json`](../../data/networks/pilot_es_hypothetical/v8E/manifest.json)).

### 6.1. `S_ref` (8E) contra `S_base` (8D)

| Par | 8D (km) | 8E (km) | 8E perto da 8D | 8D perto da 8E |
|---|---:|---:|---:|---:|
| O1-D1 | 114,8 | 110,1 | 70% | 67% |
| O1-D2 | 138,4 | 131,7 | 55% | 53% |
| O2-D1 | 46,6 | 47,3 | 99% | 99% |
| O2-D2 | 81,7 | 68,9 | 21% | 18% |
| O3-D1 | 252,7 | 252,8 | 63% | 62% |
| O3-D2 | 276,3 | 274,4 | 56% | 55% |

`S_duto` contra `S_afast`: de −5,1 a +10,7 km, proximidade de 43 a 94%.
`S_amb` mudou mais que o `S_ref` (até −28 km em O3-D2). `S_dist` é idêntico.

Os traçados de referência passam a cerca de 200 m de terra indígena em O1 e O3.
Isso não os classifica (modal indefinido), mas é condicionante a avaliar.

### 6.2. Aba Modelar

Lê a 8E, mantém a identidade visual, mostra a 8D como comparação, a estabilidade
por par e a camada de frequência de uso. Publicada em 14/12/2026.

Defeito anterior corrigido: `pilot-es/rivers.geojson` (8C) grava `NaN` em rios sem
nome e não é JSON válido, então a camada de rios não carregava. O arquivo
histórico foi mantido; a 8E usa uma cópia válida.

### 6.3. Capturas locais

Em `data/interim/pilot_es/capturas_8E/` (fora do Git), com escala, versão, grade
e cenário na legenda:

| Arquivo | Conteúdo |
|---|---|
| `01_referencia.png` | `S_ref`, estado inteiro |
| `02_referencia_vs_8D.png` | `S_ref` e 8D |
| `03_duto.png` | `S_duto` e 8D |
| `04_frequencia.png` | frequência de uso |
| `05_todos_cenarios_O2_D2.png` | todos os cenários de O2-D2 |
| `06_` e `07_referencia_vs_8D_*.png` | norte e sul ampliados |
| `08_frequencia_sul.png` | frequência ampliada |
| `09_duto_norte.png` | duto ampliado |

As capturas são a 250 m. A comparação com 500 m está nas tabelas (§5), sem mapa
próprio.

## 7. TTEA

Nenhum custo foi calculado. O duto terrestre vale para **100–500 km** e
**1.000–20.000 t/d**:

- **Comprimento dentro da faixa:** O1 (110 a 149 km) e O3 (253 a 291 km) em
  `S_ref` e `S_duto`.
- **Fora:** O2 (47 a 73 km) e `S_dist` O1-D1 (88 km).
- **Vazão:** não há volume de CO₂ capturável confirmado para nenhuma origem, então
  as premissas são insuficientes mesmo para os pares dentro da faixa.

Condições em [ADR-0009](../decisions/ADR-0009-ttea-basis-and-boundary.md).

## 8. Execução e integridade

| Passo | Quantidade | Duração |
|---|---|---|
| Preparo das classes e eventos (250 e 500 m) | 2 grades | 1 min 54 s |
| Cenários | 138 linhas (11 cenários × 6 pares × 2 resoluções, mais 6 comparações) | cerca de 84 min, junto com as duas linhas abaixo |
| Variantes da planície e das travessias | 84 linhas | |
| Sensibilidade | 300 individuais e 2.400 conjuntas (200 sorteios × 6 pares × 2) | |
| Geração dos corredores | 66 traçados | 8 min 40 s; repetida uma vez |

Semente 20261214. Nenhum par sem caminho, nenhuma linha duplicada, nenhum erro
nos logs. A segunda geração, feita para incluir a cópia válida dos rios, produziu
`corridors.geojson`, `meta.json` e `frequency.png` idênticos aos da primeira.
Memória não foi registrada durante a execução; medida depois: pico de 0,4 GB a
500 m e 1,0 GB a 250 m.

Conferido após a execução: os 25 pesos de `S_ref` são os da Matriz 0.2; o
registro e a sensibilidade apontam para o hash vigente de `v8E/parameters.json`;
os hashes dos manifestos conferem (textos com finais de linha normalizados).

Proveniência: fontes em
[`vmbe-sources.csv`](../../data/assumptions/vmbe-sources.csv) e
[`layers_inventory.csv`](../../data/networks/pilot_es_hypothetical/layers_inventory.csv).
O código não está em commit; a execução corresponde à árvore de trabalho sobre
`889497a`.

## 9. Limitações

- Método não calibrado nem validado externamente; sem parecer jurídico.
- APP do CAR consultada em 14/12/2026 para os 66 traçados
  (`scripts/fetch_app_along_corridors.py`, camada `geonode:APPS_1` do GeoBases-ES,
  EPSG:31984, polígonos; licença não verificada): 0,80 a 23,59 km por traçado; no
  `S_ref`, 1,15 a 19,53 km. É informação autodeclarada, só de imóveis rurais
  cadastrados, sem validação confirmada. Entra como condicionante "APP declarada
  (CAR)"; nenhuma classificação mudou e o roteamento não a usa. Resultado em
  `data/networks/pilot_es_hypothetical/v8E/app/`, com `app_source.json`; as tabelas
  em `v8E/` seguem sem APP, como referência.
- Sem camadas de geotecnia, fundiário, servidão, inundação, população, dispersão
  de CO₂ e outros bens culturais.
- Origens e destinos fixos; o efeito de deslocá-los não foi testado.
- A faixa 0,5–2 é hipótese de teste, não distribuição validada.
- Resultados da matriz e das leituras montados por IA a partir de fontes parciais.

## 10. Próximos passos (nenhum iniciado)

1. Sua revisão dos resultados, das capturas e da
   [proposta de parametrização](../architecture/parametrizacao.md).
2. Confirmar licença e situação de validação da APP do CAR.
3. Ler o relatório de geodiversidade da SGB e procurar camada de inundação.
4. Conferência jurídica da ADPF 935 e da Lei 15.190.
5. Volumes de CO₂ por origem, antes de qualquer TTEA.
