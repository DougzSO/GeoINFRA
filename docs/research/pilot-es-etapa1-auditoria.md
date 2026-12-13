# Etapa 1 — auditoria dos critérios e benchmark (piloto ES)

Data: 13/12/2026. Base: commit `329917c` (Lote 8C). Nenhum corredor foi
recalculado; portal, scripts de geração e resultados anteriores não mudaram.

Este relatório é uma triagem técnica. **Não é parecer jurídico** e não conclui
viabilidade técnica, econômica ou ambiental.

**Situação:** Etapa 1 concluída e aprovada em 13/12/2026. A implementação está no
[Lote 8D](pilot-es-lote8d.md). Contagens de sítios e cavernas por linha foram
retiradas das tabelas versionadas; a versão completa fica em
`data/interim/pilot_es/audit_etapa1_full/`.

Saídas em
[audit_etapa1/](../../data/networks/pilot_es_hypothetical/audit_etapa1/):
`criteria_matrix.csv`, `classification_comparison.csv`, `corridor_metrics.csv`,
`benchmark_pipelines.csv` e `benchmark_summary.csv`. Reprodução (lê
`data/raw/` e a grade em cache):

```powershell
.\.venv\Scripts\python.exe scripts\audit_restrictions_benchmark.py
```

## 1. O que são as 36 alternativas

3 origens × 2 destinos × 6 cenários de custo, por caminho de menor custo em
grade terrestre de 250 m. A grade de 500 m é só sensibilidade. São
**corredores terrestres preliminares, com modal ainda não definido**.

## 2. Principais conclusões

1. As 36 saíam `RESTRICTED` por dois gatilhos: 5 km de terra indígena ou
   quilombo (32) e concessão ou licenciamento mineral (30). Nenhuma cruza terra
   indígena, quilombo ou UC de proteção integral.
2. O raio de 5 km não deve ser regra genérica: na lei, é um gatilho de
   manifestação para tipologias e situações territoriais específicas.
3. Retirado o raio, **a classificação proposta continua “Requer avaliação
   específica” nas 36**, porque todas cruzam APP declarada e há interferências
   minerárias ou em UC. O ganho é explicar o motivo de cada uma.
4. Os gasodutos existentes cruzam áreas que o roteamento evita. Isso mostra que
   os bloqueios e penalidades são mais cautelosos que o padrão observado, mas
   não que o padrão observado seja conforme.

## 3. Lei 15.190/2025

Texto: cópia da Câmara dos Deputados em
[documents_manifest.csv](../../data/networks/pilot_es_hypothetical/documents_manifest.csv)
e conferência na página do
[Planalto](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15190.htm)
(resumo automatizado, página truncada; não apareceu alteração nos arts. 43 e 44).

| Dispositivo | Conteúdo | Natureza |
|---|---|---|
| Art. 43, I e Anexo | Envio do termo de referência à autoridade envolvida quando houver, nas distâncias do Anexo, terra indígena homologada, área interditada por indígenas isolados ou área quilombola titulada. Implantação de dutos: 8 km na Amazônia e **5 km nas demais regiões** | Gatilho de consulta. Não é afastamento obrigatório nem exclusão |
| Art. 43, II | Intervenção em bens culturais protegidos, na ADA ou na área de influência direta sugerida | Gatilho de consulta |
| Art. 43, III | UC ou zona de amortecimento na ADA, exceto APA | Gatilho de consulta |
| Art. 44, I | Manifestação sobre os estudos quando houver TI homologada, área interditada ou quilombo titulado **na AID** (sem raio fixo) | Gatilho de consulta |
| Art. 44, II | Intervenção em bens culturais na AID | Gatilho de consulta |
| Art. 44, III | UC ou zona de amortecimento na ADA, exceto APA | Gatilho de consulta |
| Art. 42 e art. 44, § 6º | A manifestação não vincula a decisão da autoridade licenciadora | Regra de procedimento |

A exceção da APA nos arts. 43 e 44 dispensa essa manifestação específica; **não
autoriza intervenção**. Zoneamento, plano de manejo, APP e demais regras seguem
aplicáveis. Condicionantes são as definidas pela autoridade licenciadora;
distâncias como 250 m neste relatório são hipóteses de planejamento, salvo
quando indicada a norma.

Aplicação aos dados: as 4 terras indígenas constam como “Regularizada”. **Nenhum
quilombo das camadas está titulado** (INCRA: 0 de 9; IBGE: fases de RTID a
decreto). Para um modal dutoviário, o art. 43 I alcançaria as terras indígenas
(32 alternativas) e não os quilombos, salvo atualização da titulação.

### ADI 7913 no STF — não verificada

Consulta em 13/12/2026: o portal do STF respondeu HTTP 403 ao acesso
automatizado, que não foi contornado. **Não há confirmação oficial do andamento.**
A lei foi tratada como vigente, sem afirmar que não existe decisão. Conferir
manualmente em
<https://portal.stf.jus.br/processos/detalhe.asp?incidente=7468448>.

## 4. Matriz de critérios

Campos completos (fundamento, fonte, natureza, regra, tratamento atual,
proposta, afetadas e limitações) em
[criteria_matrix.csv](../../data/networks/pilot_es_hypothetical/audit_etapa1/criteria_matrix.csv).

| Critério | Hoje | Proposta | Afetadas (36) |
|---|---|---|---:|
| UC de proteção integral | exclusão | exclusão | 0 |
| RPPN | exclusão (grupo da proteção integral) | avaliação específica, evitada | 0 |
| Monumento natural e refúgio | bloqueio | condicionante, penalidade alta | 0 |
| APA | penalidade | condicionante | 10 |
| Demais UC de uso sustentável | penalidade | consulta | 27 |
| Zona de amortecimento estadual | penalidade | consulta | 10 |
| TI ou quilombo sobrepostos | bloqueio | avaliação específica, evitados | 0 |
| TI até 5 km | restringe | informação (gatilho se dutoviário) | 32 |
| Quilombo até 5 km | restringe | informação | 10 |
| Manguezal | bloqueio | condicionante forte, evitado | 0 |
| Sítio interceptado | bloqueio | consulta, evitado | 0 |
| Sítio até 250 m | não avaliado | informação | 26 |
| Caverna até 250 m | só a célula | avaliação específica | 0 |
| Título minerário de produção | restringe | condicionante | 30 |
| Requerimento de lavra ou licenciamento | ignorado | condicionante | 32 |
| Pesquisa e disponibilidade | ignorado | informação | 36 |
| APP (CAR) | só medida | condicionante | 36 |
| Vegetação, travessias, declividade, planícies, risco | penalidade | penalização e condicionante | — |
| Geotecnia, fundiário, servidão | não avaliado | dado insuficiente (aviso) | 36 |

### Mudanças e motivos

- **RPPN:** é unidade de uso sustentável (art. 14, VII). A severidade vem do
  art. 21, § 2º, que só admite pesquisa e visitação.
- **5 km:** deixa de classificar, pois o modal é indefinido e a lei o trata como
  consulta.
- **Monumento natural e refúgio:** a lei admite compatibilização em área
  privada; bloqueio absoluto é mais restritivo que a norma.
- **Mineração:** separada por fase. Requerimento de lavra passa a ser informado;
  pesquisa não classifica. Nenhuma fase é impedimento absoluto.
- **APP:** passa a contar como condição legal. Intervenção é admitida por
  utilidade pública (art. 8), mediante autorização. O CAR é declarado, não
  validado.
- **Cavernas e sítios:** separadas interseção, área de influência e
  proximidade.

### Outras referências

| Tema | Fonte consultada em 13/12/2026 | Situação |
|---|---|---|
| RPPN | [Lei 9.985/2000 (Planalto)](https://www.planalto.gov.br/ccivil_03/leis/l9985.htm) | texto lido |
| Mata Atlântica | [Lei 11.428/2006 (Planalto)](https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2006/lei/l11428.htm) | art. 14 §§ 1º e 2º constam revogados pela Lei 15.190 |
| Mineração e dutos | [Bloqueio de área (ANM)](https://www.gov.br/anm/pt-br/acesso-a-informacao/perguntas-frequentes/bloqueio-de-area) | trecho de busca; atualidade não confirmada |
| Cavernas | [Decreto 99.556 (Planalto)](http://www.planalto.gov.br/ccivil_03/decreto/1990-1994/d99556.htm), [liminar na ADPF 935 (STF)](https://portal.stf.jus.br/noticias/verNoticiaDetalhe.asp?idConteudo=480506&ori=1), [CONAMA 347/2004](https://conama.mma.gov.br/?amp=&amp=&id=443&option=com_sisconama&task=arquivo.download) | só trechos de busca; conferir vigência |
| Dutos (RTDT) | [Manual de classe de locação (ANP)](https://www.gov.br/anp/pt-br/assuntos/movimentacao-estocagem-e-comercializacao-de-gas-natural/transporte-de-gas-natural/arquivos/manual_orientativo_classe_de_locacao_sim_22_08_2023_rev2_final_sim_set_23.pdf) | trecho de busca; Resolução ANP 6/2011 consolidada não obtida |

ISO 27913:2024 e DNV-RP-F104 **não foram consultadas** (normas pagas). Densidade
populacional e classe de locação do RTDT não foram calculadas; a mancha urbana é
apenas um indicador indireto.

## 5. Benchmark com dutos existentes

Fonte: camadas 366 e 367 do snapshot IPR/PUCRS de 13/12/2026, recortadas à área
terrestre do ES, com as mesmas camadas dos corredores. Excluídos: 5 trechos
indicativos, 1 de distribuição, 1 sem trecho terrestre relevante.

**Situação operacional:** os gasodutos incluídos têm `Categoria = Existente` e a
camada de óleo não informa categoria. Nada disso comprova operação atual.

**Traçados repetidos:** 9 registros coincidem com outro (dutos paralelos ou
duplicidade) e contam uma vez: 11 → 9 de transporte e 42 → 35 de escoamento. Há
ainda sobreposição parcial no escoamento. Um registro chamado “Ramal Anamã”
(nome de ramal do Amazonas) tem geometria no ES: anomalia da fonte.

Valores por 100 km de traçado, salvo indicação.

| Indicador | Transporte | Escoamento | Óleo | Corredores (referência) |
|---|---:|---:|---:|---:|
| Traçados / km terrestres | 9 / 539 | 35 / 244 | 16 / 203 | 6 / 910 |
| km em UC de proteção integral | 1,22 | 0 | 0 | 0 |
| km em terra indígena | 4,06 | 0 | 0 | 0 |
| km em quilombo | 3,04 | 0 | 0 | 0 |
| km a até 5 km de TI | 18,0 | 0 | 0 | 15,0 |
| km em título minerário de produção | 2,2 | 2,1 | 1,3 | 0,6 |
| km em requerimento de lavra | 8,1 | 11,0 | 12,8 | 3,2 |
| km em área urbana densa | 3,4 | 1,1 | 0,9 | 0,6 |
| km em vegetação nativa e inicial | 10,3 | 5,7 | 4,4 | 1,6 |
| km em brejo | 4,6 | 17,1 | 16,0 | 0,2 |
| km em planície | 41 | 93 | 99 | 19 |
| Travessias menores (nº) | 35 | 29 | 25 | 29 |
| Travessias médias (nº) | 7,2 | 1,2 | 0,5 | 3,2 |
| Travessias maiores (nº) | 2,4 | 2,9 | 1,0 | 0,9 |
| Sítios interceptados (nº) | 5,6 | 1,6 | 1,5 | 0 |
| Sítios a até 250 m (nº) | 15,8 | 11,1 | 8,9 | 1,8 |
| Declividade média (%) | 4,7 | 1,1 | 1,0 | 5,7 |

APP do CAR e declividade geotécnica não foram avaliadas nos dutos.

Como ler:

- Só o transporte é comparável a um corredor de gasoduto, e nossos corredores
  nem têm modal definido. A comparação é exploratória.
- O cenário com colocalização ficou fora (é atraído pelos próprios dutos).
- A diferença é em parte esperada: o roteamento **penaliza ou bloqueia** essas
  classes por construção.
- Sobreposições atuais podem ser anteriores à delimitação, licenciadas, ou
  erro de posição. Não foi verificado.
- Declividade, planícies e brejos refletem a posição dos campos e terminais no
  litoral norte.

## 6. Comparação das classificações

| Classificação | Atual | Só interferências específicas | Proposta (com APP) |
|---|---:|---:|---:|
| Sem conflito identificado nesta triagem | 0 | 4 | 0 |
| Requer avaliação específica | 36 | 32 | 36 |
| Incompatível com critério de exclusão | 0 | 0 | 0 |
| Dados insuficientes | 0 | 0 | 0 |

A variante sem APP **não é recomendada**: chamaria de “sem conflito” quatro
alternativas de Aracruz à UTGC que cruzam APP e, em três casos, passam a 0,35 km
de terra indígena. A tabela por alternativa está no anexo.

## 7. Recomendação para a Etapa 2

1. Adotar a classificação proposta (com APP) e mostrar, por corredor,
   **interferências específicas** separadas das **condições gerais**.
2. **Não recalcular as rotas agora.** As mudanças propostas alteram rótulos e
   apresentação. Só o tratamento de monumento natural, refúgio e cavernas
   alteraria a superfície de custo, e isso merece revisão especializada antes.
3. Gerar versão nova em pasta própria, preservando 8B e 8C.
4. Sítios e cavernas: não publicar geometrias. Mostrar por corredor apenas
   presença ou contagem em faixas, sem pontos nem polígonos.
5. Exibir a proximidade de TI como “gatilho potencial caso o modal seja
   dutoviário”, com a distância.
6. Antes de qualquer conclusão: conferir a ADI 7913, obter RTDT consolidado,
   validar a matriz com especialista e registrar um ADR que revise o ADR-0007.

## 8. Limitações e pendências

- **Exposição atual:** o portal publicado ainda mostra sítios arqueológicos e
  cavernas, e os arquivos estão no histórico do Git. Nada foi alterado nesta
  etapa.
- A verificação das normas usou em parte trechos de busca; ver a coluna de
  situação.
- Lacunas anteriores permanecem: FUNAI, MapBiomas, geotecnia, fundiário,
  licenças do GeoBases-ES e área marítima.
- Precisão posicional dos dutos e das camadas não informada.
- Roadmap v2 externo: encontrado e usado como referência, sem edição. Sugestão
  para a próxima revisão dele: registrar esta auditoria junto ao item 5.6.5 e o
  benchmark como insumo do Lote 15.

## Anexo — alternativas

Todas passam de “RESTRICTED” para “Requer avaliação específica”.

| Origem → destino | Cenário | Interferências específicas | APP CAR (km) | Distância a TI (km) | Motivo da mudança no texto |
|---|---|---|---:|---:|---|
| Tubarão → Lagoa Parda | Menor distância | APA, UC sustentável, título minerário, requerimento | 6,22 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → UTGC | Menor distância | APA, UC sustentável, título minerário, requerimento | 7,05 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → Lagoa Parda | Menor distância | APA, UC sustentável, título minerário, requerimento | 2,22 | 0,1 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → UTGC | Menor distância | UC sustentável, título minerário, requerimento | 2,85 | 0,1 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Cachoeiro → Lagoa Parda | Menor distância | APA, UC sustentável, amortecimento, título minerário, requerimento | 16,03 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Cachoeiro → UTGC | Menor distância | APA, UC sustentável, amortecimento, título minerário, requerimento | 16,87 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → Lagoa Parda | Referência | UC sustentável, título minerário, requerimento | 6,15 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → UTGC | Referência | UC sustentável, título minerário, requerimento | 7,0 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → Lagoa Parda | Referência | UC sustentável, título minerário, requerimento | 1,33 | 0,3 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → UTGC | Referência | nenhuma | 2,99 | 0,3 | raio de 5 km deixa de classificar; passa a depender só da APP |
| Cachoeiro → Lagoa Parda | Referência | UC sustentável, amortecimento, título minerário, requerimento | 18,3 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Cachoeiro → UTGC | Referência | UC sustentável, amortecimento, título minerário, requerimento | 19,15 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → Lagoa Parda | Peso ambiental reforçado | UC sustentável, título minerário, requerimento | 4,17 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → UTGC | Peso ambiental reforçado | UC sustentável, requerimento | 8,65 | 0,2 | raio de 5 km deixa de classificar; APP e interferências explicitadas |
| Aracruz → Lagoa Parda | Peso ambiental reforçado | UC sustentável, título minerário, requerimento | 1,23 | 0,3 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → UTGC | Peso ambiental reforçado | nenhuma | 5,68 | 0,3 | raio de 5 km deixa de classificar; passa a depender só da APP |
| Cachoeiro → Lagoa Parda | Peso ambiental reforçado | UC sustentável, título minerário, requerimento | 20,87 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Cachoeiro → UTGC | Peso ambiental reforçado | UC sustentável, título minerário, requerimento | 25,35 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → Lagoa Parda | Faixas existentes | APA, UC sustentável, título minerário, requerimento | 3,88 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → UTGC | Faixas existentes | APA, UC sustentável, título minerário, requerimento | 5,11 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → Lagoa Parda | Faixas existentes | UC sustentável, título minerário, requerimento | 1,14 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → UTGC | Faixas existentes | APA, UC sustentável, título minerário, requerimento | 2,37 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Cachoeiro → Lagoa Parda | Faixas existentes | APA, UC sustentável, amortecimento, título minerário, requerimento | 19,59 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Cachoeiro → UTGC | Faixas existentes | APA, UC sustentável, amortecimento, título minerário, requerimento | 20,83 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → Lagoa Parda | Afastamento de TI e quilombos | título minerário, requerimento | 7,26 | 5,1 | mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → UTGC | Afastamento de TI e quilombos | título minerário, requerimento | 8,24 | 5,1 | mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → Lagoa Parda | Afastamento de TI e quilombos | requerimento | 2,38 | 1,8 | raio de 5 km deixa de classificar; APP e interferências explicitadas |
| Aracruz → UTGC | Afastamento de TI e quilombos | nenhuma | 3,23 | 1,8 | raio de 5 km deixa de classificar; passa a depender só da APP |
| Cachoeiro → Lagoa Parda | Afastamento de TI e quilombos | amortecimento, título minerário, requerimento | 19,51 | 5,1 | mineração vira condicionante; APP e interferências explicitadas |
| Cachoeiro → UTGC | Afastamento de TI e quilombos | amortecimento, título minerário, requerimento | 20,49 | 5,1 | mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → Lagoa Parda | Só exclusões documentadas bloqueadas | UC sustentável, título minerário, requerimento | 6,15 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Tubarão → UTGC | Só exclusões documentadas bloqueadas | UC sustentável, título minerário, requerimento | 7,0 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → Lagoa Parda | Só exclusões documentadas bloqueadas | UC sustentável, título minerário, requerimento | 1,33 | 0,3 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Aracruz → UTGC | Só exclusões documentadas bloqueadas | nenhuma | 2,99 | 0,3 | raio de 5 km deixa de classificar; passa a depender só da APP |
| Cachoeiro → Lagoa Parda | Só exclusões documentadas bloqueadas | UC sustentável, amortecimento, título minerário, requerimento | 18,3 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
| Cachoeiro → UTGC | Só exclusões documentadas bloqueadas | UC sustentável, amortecimento, título minerário, requerimento | 19,15 | 0,2 | raio de 5 km deixa de classificar; mineração vira condicionante; APP e interferências explicitadas |
