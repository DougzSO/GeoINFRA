# Lote 8E-1 — fundamentação e validação metodológica dos critérios (VMBE)

Data: 14/12/2026. Metodologia: [`vmbe.md`](../modeling/vmbe.md). Pesos,
corredores, TTEA e plataforma pública **não foram alterados**.

## 1. O que a VMBE substitui

| Antes | Agora (proposto, [ADR-0011](../decisions/ADR-0011-vmbe.md)) |
|---|---|
| Três revisões externas obrigatórias (ambiental, social, engenharia) | Fundamentação por critério, registro com hash e sensibilidade |
| `route-weight-review.csv` como porta de liberação | Preservado como histórico, sem alteração |
| Custos bloqueados até a revisão | Liberação condicionada a método, limites do TTEA e aprovação dos resultados |

## 2. Situação da fundamentação (35 itens do modelo)

`parameters.json` tem **35 itens** (33 classes e 2 fatores de co-localização),
não 36. Nenhum item foi criado para completar a contagem.

| Situação | Itens |
|---|---|
| fundamentado (10) | `uc_mona_rvs`, `uc_uso_sustentavel`, `mangue`, `vegetacao_nativa`, `caverna`, `terra_indigena`, `quilombola`, `entorno_ti_quilombola`, `sitio_arqueologico`, `declividade_45g` |
| parcial (17) | `uc_exclusao`, `uc_apa`, `zona_amortecimento`, `vegetacao_inicial`, `restinga_campo`, `massa_dagua`, `urbana_densa`, `urbana_outras`, `mineracao_concessao`, três travessias, quatro faixas de declividade, `colocation_pipeline` |
| hipótese (7) | `brejo`, `assentamento`, `afloramento`, `planicie`, `escarpa`, `setor_risco`, `colocation_road_rail` |
| lacuna (1) | `uso_desconhecido` |

A situação vale para a **relevância do critério**. Todos os pesos são hipóteses
não calibradas.

## 3. Avaliação das fontes

As fontes estão em [`vmbe-sources.csv`](../../data/assumptions/vmbe-sources.csv).
Leitura parcial significa apenas os artigos ou trechos citados.

- **Legislação:** textos compilados do Planalto para as leis e decretos federais.
  A vigência de cada dispositivo, as ações judiciais (ADI 7913, ADPF 935) e a
  regulamentação posterior não foram verificadas.
- **CONAMA 001/1986:** art. 5º, I exige considerar alternativas de localização.
  Aplicar a duto de CO₂ é interpretação. CONAMA 347/2004 e 428/2010 não foram
  relidas.
- **Normas de engenharia:** o RTDT da ANP (2011) trata da segurança operacional
  de oleodutos e gasodutos, sem CO₂. A ISO 27913 só foi lida em prévia. A
  DNV-RP-F104 de 2026 é paga. **Nenhum critério brasileiro de traçado para duto
  de CO₂ foi encontrado.**
- **Literatura:** apoia o método (superfície de custo multicritério, variação de
  pesos, sensibilidade à resolução). Não fornece pesos para o Espírito Santo.
- A cópia da DNV-RP-F104 de 2021 traz aviso de licença nominal e não foi usada.

### Pesos publicados, só para comparação

Lütz et al. (2026), rede de CO₂ na Alemanha, células de ~1 km: densidade
populacional de 1 a 99; declividade de 1 a 99; reserva natural 50; corredor de
duto existente 0,8. No teste dos autores, reduzir a declividade à metade mudou o
comprimento em menos de 7%. A fórmula difere da nossa; os valores não se
transferem. Bagli et al. (2011) usam pesos atribuídos por especialistas e
perspectivas alternativas (neutra, econômica, saúde, socioeconômica).

## 4. Distâncias de referência para dutos

| | Lei 15.190/2025 | Portaria Interministerial 60/2015 |
|---|---|---|
| Implantação de dutos, demais regiões (inclui o ES) | **5 km** | **3 km** |
| Recorte amazônico | 8 km (bioma Amazônia) | 5 km (Amazônia Legal) |
| Alcance | União, estados, DF e municípios (art. 1º §1º) | FUNAI, Fundação Palmares, IPHAN e Saúde no licenciamento federal (IBAMA) |
| Terra indígena | Art. 43 I: homologadas e áreas de interdição por índios isolados | Identificadas (RCID aprovado) e áreas de interdição: recorte mais amplo |
| Quilombo | Art. 43 I: áreas tituladas | Território com RTID publicado: recorte mais amplo |
| Bens culturais | Art. 43 II: intervenção na ADA ou na AID sugerida | Regulamentação do IPHAN não obtida |
| Unidades de conservação | Art. 43 III: UC ou zona de amortecimento na ADA, exceto APA | Não é o objeto da portaria |
| Efeito | Gatilho de manifestação | Presunção de intervenção para manifestação |

**Transição (Lei 15.190):** o art. 60 aplica as novas regras aos processos
iniciados após a vigência; os em curso concluem a etapa atual e então a seguem.
O art. 67 fixa vigência 180 dias após a publicação. A data de publicação e a data
efetiva não foram conferidas em fonte independente, nem as datas dos vetos
derrubados. O art. 66 não revoga expressamente a portaria.

**Leitura adotada:** para processos sob a Lei 15.190, usar 5 km. Os 3 km ficam
como referência anterior e comparativa, **não como alternativa válida para novos
processos**. A prevalência da lei é interpretação, pendente de confirmação
jurídica. A competência (federal ou estadual) para licenciar um duto de CO₂ não
foi verificada.

Nenhuma das duas é afastamento obrigatório ou exclusão. Como o modal dos
corredores é indefinido, nenhuma é aplicada a eles. A classificação do 8D, que
marca `RESTRICTED` a até 5 km, é anterior a esta análise e não foi alterada;
convém revê-la na etapa 2.

## 5. Sensibilidade

Executada com [`scripts/vmbe_sensitivity.py`](../../scripts/vmbe_sensitivity.py)
sobre `S_base`, grade de 250 m, que antes reproduz os seis comprimentos
publicados. Saídas e manifesto (semente 20261214, hashes) em
`data/networks/pilot_es_hypothetical/vmbe/`.

### 5.1. Teste conjunto (200 rodadas, 25 pesos simultâneos, 0,5× a 2×)

| Par | Comprimento base (km) | Mín. / mediana / máx. (km) | Fração a até 1 km do base: mín. / mediana | Rodadas com ≥ 90% |
|---|---:|---|---|---:|
| O1-D1 | 114,8 | 108,0 / 115,4 / 132,5 | 0,45 / 0,78 | 20% |
| O1-D2 | 138,4 | 131,4 / 138,5 / 147,8 | 0,33 / 0,80 | 24% |
| O2-D1 | 46,6 | 42,1 / 46,6 / 79,1 | 0,16 / 0,85 | 29% |
| O2-D2 | 81,7 | 64,9 / 78,0 / 91,2 | 0,10 / 0,74 | 26% |
| O3-D1 | 252,7 | 247,9 / 258,7 / 278,2 | 0,40 / 0,73 | 5% |
| O3-D2 | 276,3 | 270,4 / 280,4 / 292,0 | 0,41 / 0,74 | 6% |

**Pelo critério proposto (90% das rodadas mantendo 90% do traçado), nenhum dos
seis corredores é estável.** O comprimento mediano muda pouco, mas o traçado
muda: os corredores de `S_base` são um desenho entre vários quase equivalentes e
não devem ser lidos como localização preferida.

Nenhuma rodada ficou sem caminho. A ordem dos comprimentos (D1 menor que D2;
O2 < O1 < O3) se manteve em 100% das rodadas, o que é pouco informativo, porque
decorre sobretudo das distâncias entre os pontos.

### 5.2. Teste individual (um peso por vez, 0,5× e 2×)

Contagem sobre 12 combinações (2 multiplicadores × 6 pares):

| Peso | Combinações com menos de 90% do traçado | Menor fração | Maior variação de comprimento |
|---|---:|---:|---:|
| `planicie` | 10 | 0,22 | 45% |
| `massa_dagua` | 4 | 0,22 | 14% |
| `travessia_media` | 4 | 0,63 | 5% |
| `travessia_menor` | 3 | 0,81 | 9% |
| `vegetacao_nativa` | 3 | 0,67 | 5% |
| `vegetacao_inicial` | 3 | 0,84 | 3% |
| `declividade_8_15`, `zona_amortecimento` | 2 | ≥ 0,83 | ≤ 2% |
| `brejo`, `urbana_densa`, `urbana_outras` | 1 | ≥ 0,84 | ≤ 4% |
| demais 14 | 0 | ≥ 0,92 | ≤ 2% |

`planicie` é o peso que mais muda o resultado e é **hipótese sem fonte**: é a
prioridade de fundamentação da etapa 2. Peso sem efeito aqui não é peso
irrelevante: o teste vale só para estes pares de origem e destino.

No teste individual, um multiplicador pode inverter a ordem dentro de uma família
(por exemplo, `declividade_30_47` a 2× supera `declividade_25_45g`). No teste
conjunto a ordem é preservada.

## 6. Outros testes de robustez

- **Resolução:** 500 m contra 250 m mudou o comprimento de −11% a +43%, sem
  mudar a classificação (Lote 8C). É uma incerteza da mesma ordem ou maior que a
  dos pesos sobre o comprimento e não deve ser ignorada.
- **Dados ausentes:** sem camadas de geotecnia, fundiário, servidão, inundação,
  população, dispersão de CO₂ e outros bens culturais. O efeito não é testável
  hoje e não vale como zero.
- **Exclusão contra penalidade:** `S_perm` (grupo B vira penalidade 30) dá o
  mesmo resultado de `S_base`: nas condições atuais, o bloqueio do grupo B não
  altera os traçados. O grupo A não foi testado como penalidade.
- **Cenários:** propostos em [`vmbe.md`](../modeling/vmbe.md), não executados.

## 7. Comparação com infraestrutura real

Por 100 km, gasodutos de transporte (538,8 km) passam por 41,5 km de planície,
35,5 travessias pequenas, 3,4 km de área urbana densa, 1,2 km de UC de proteção
integral, 8,1 km de títulos minerais de produção e 18,0 km a até 5 km de terra
indígena. Os corredores de referência passam por 18,6 km de planície e 0,2 km de
urbana densa. O modelo evita áreas que a infraestrutura real atravessa; isso não
indica qual está certo, pois datas, licenças e condições dos dutos não foram
conferidas. Valores completos na matriz e em
`audit_etapa1/benchmark_summary.csv`.

## 8. Achados a corrigir na etapa 2 (nada foi alterado)

1. `parameters.json` cita o Decreto 99.556/1990 para cavernas; ele foi revogado
   pelo Decreto 10.935/2022 (art. 12).
2. `uc_exclusao` junta RPPN (uso sustentável) com proteção integral.
3. Travessias são penalizadas por célula percorrida, não por travessia.
4. `escarpa` e as faixas de declividade podem contar a mesma dificuldade duas
   vezes.
5. O texto de base de `colocation_*` não existe em `parameters.json`.

## 9. Limitações

- Método não calibrado nem validado externamente.
- Sem parecer jurídico; interpretações estão marcadas como tal.
- A matriz foi montada por IA a partir de leituras parciais e precisa da sua
  revisão.
- Os corredores seguem hipotéticos, sem conexão de CO₂ confirmada.
- **TTEA:** o duto terrestre vale para 100–500 km e 1.000–20.000 t/d. Os
  corredores de Aracruz (38–94 km) e parte dos de Tubarão ficam fora; nenhum
  custo foi recalculado.
- PDFs foram lidos por extração de texto; tabelas e figuras podem faltar.

## 10. Próximo passo

Aprovar (ou ajustar) a matriz, o ADR-0011, os cenários propostos e o critério de
estabilidade. Só então aplicar mudanças em `parameters.json` e regenerar os
corredores.
