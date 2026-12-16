+++
title = "Metodologia e desenvolvimento"
description = "Critérios para identificar infraestrutura, qualificar dados, modelar conectividade e avaliar rotas logísticas multimodais."
kicker = "MÉTODO E CRITÉRIOS"
lead = "A análise parte de fontes rastreáveis e separa evidência geográfica, conexão operacional, rota candidata e validação técnica."
status = "MÉTODO EM ESPECIFICAÇÃO · ROTEAMENTO NÃO IMPLEMENTADO"
aliases = ["/dutoviario/", "/multimodal/", "/rotas-restricoes/"]
+++

## 1. Escopo e modalidades

O projeto investiga alternativas para transporte de fluidos, com foco inicial em CO₂ com contaminantes e cenários dutoviários. A análise pode abranger infraestrutura dutoviária, rodoviária, ferroviária, aquaviária, portos, terminais, origens, destinos e instalações de processamento. A comparação exige fronteiras e premissas equivalentes; nenhuma modalidade está presumida como conectada, operacionalmente disponível ou apta a transportar CO₂.

| Modal | Equipamentos e infraestrutura | Parâmetros de comparação a obter |
|---|---|---|
| Dutoviário | Dutos, estações, terminais, interconexões e equipamentos de compressão/condicionamento | Pressão e condições de transporte; diâmetro, material, capacidade, integridade, operação e autorização |
| Rodoviário | Rede e acessos, veículos, equipamentos de acondicionamento, áreas de carga/descarga e terminais | Tipo e capacidade do veículo; frequência; pressurização/acondicionamento; consumo energético, pedágios, custos operacionais, circulação, acesso a terminais e limitações de rota |
| Ferroviário | Linhas, pátios, composição, vagões, terminais e equipamentos de transferência | Composição e quantidade de vagões; capacidade e disponibilidade; condições de carregamento/descarga; operador, restrições operacionais e custos |
| Aquaviário e marítimo | Hidrovias, eclusas, embarcações, portos, terminais, armazenagem e acessos | Tipo/capacidade da embarcação; acondicionamento; operações portuárias, transbordo, navegação, sazonalidade e restrições |

Esses são critérios de investigação, não atributos já disponíveis para todos os ativos. Para qualquer modalidade, capacidade efetiva, disponibilidade, autorização, consumo, tarifas/custos e condições de transferência devem ter fonte, unidade, escopo e data; lacunas permanecem pendentes, sem estimativas substitutas.

Fontes prioritárias em investigação incluem EPE e ANP para infraestrutura energética/dutoviária; DNIT/SNV para rodovias e hidrovias; ANTT e DNIT para ferrovias; e ANTAQ para portos e instalações aquaviárias. A Infra S.A. é um portal candidato para camadas de transportes. Consulte o [catálogo de fontes e serviços]({{< relref "../dados-geoespaciais/index.md" >}}), que individualiza as camadas já registradas e indica quando a origem primária ou a condição de espelho ainda não foi confirmada.

## 2. Identificação e qualificação da infraestrutura

Uma fonte pública é ponto de partida para investigação, não prova de que a infraestrutura está existente ou operacional. Para cada camada devem ser identificados produtor e publicador, serviço/camada, geometria, CRS, atributos e unidades, cobertura, data de referência, atualização, licença, limitações e evidência de acesso.

### Referências dutoviárias investigadas

- [WEBMAP EPE](https://gisepeprd2.epe.gov.br/webmapepe/) e [camada ArcGIS REST de gasodutos de transporte](https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55): atributos publicados incluem categoria, diâmetro, extensão, municípios de origem/destino, pressão máxima e transportadora; semântica, atualização e reutilização precisam ser conferidas.
- [GeoMaps ANP](https://geomaps.anp.gov.br/): portal que deve ser decomposto em serviços e camadas específicas, não tratado como uma API única.

Na consulta exploratória EPE registrada em 03/12/2026, a camada 55 informou 129 feições; uma amostra local de 25 feições GeoJSON foi obtida. O serviço declarou geometria Polyline e EPSG:4674; a amostra foi serializada em EPSG:4326. Os atributos identificados incluem `Diam_Pol_x` (diâmetro em polegadas), `COMPRIM_KM` (extensão em km) e `P_Max_Op` (pressão máxima em kgf/cm²), além de identificação, categoria, municípios, fonte e transportadora. A amostra e seus metadados permanecem em armazenamento local de trabalho, não publicados como base do portal. Isso comprova uma consulta reproduzida e uma amostra examinada, não a qualidade ou completude do conjunto, nem validação operacional, aptidão ou capacidade disponível para CO₂. Data de referência, semântica integral dos atributos, licença e condições de redistribuição continuam pendentes.

### Entregáveis da investigação dutoviária

| Entregável | Evidência disponível | O que falta |
|---|---|---|
| Inventário de camadas e endpoints | EPE camada 55 individualizada; GeoMaps ANP identificado como portal candidato. | Individualizar serviços e camadas ANP e registrar cobertura, atualização, licença e condições de acesso. |
| Amostra GeoJSON documentada | Amostra local de 25 feições da camada EPE 55; consulta informou 129. Metadados registram fonte/endpoint, data de consulta, Polyline, CRS de origem EPSG:4674, saída GeoJSON EPSG:4326 e campos solicitados/retornados. A visualização no Explorador permite zoom, arraste e consulta visual. | Confirmar licença/reuso e referência temporal; revisar geometrias, IDs, atributos e unidades antes de qualquer redistribuição ou uso analítico. A amostra local não está publicada no portal. |
| Dicionário de atributos e completude | Há nomes de campos e alguns significados/unidades registrados: diâmetro em polegadas, extensão em km e pressão máxima em kgf/cm². | Confirmar definição, unidade, domínio, nulidade, identificadores estáveis, completude e semântica com a fonte/produtor. |
| Matriz de lacunas para avaliação de CO₂ | As páginas e o catálogo registram que dados públicos não demonstram integridade, capacidade disponível ou compatibilidade. | Confrontar cada ativo com composição/fase, pressão/temperatura, materiais, integridade, operação, autorização e requisitos de segurança; nenhum ativo está qualificado. |
| Solicitação estruturada a operadores | Não há resposta operacional documentada no catálogo. | Solicitar os itens abaixo, com unidade, período, escopo, fonte e condições de acesso. |

Informações a solicitar aos operadores:

- **Identificação e situação:** identificador estável, nome, operador, produto transportado, origem/destino, estado do ativo (existente, autorizado, planejado, histórico ou fora de operação) e datas de referência.
- **Geometria e conexão:** traçado/segmentos, CRS, precisão, pontos de conexão, ramais, estações, terminais e regras de interligação.
- **Capacidade e operação:** capacidade nominal e disponível, vazões, condições operacionais, pressões de projeto/operação, diâmetros e restrições aplicáveis, com unidades e período.
- **Engenharia e integridade:** material, espessura, idade, inspeções e histórico de integridade; critérios de acesso, confidencialidade e nível de agregação devem ser acordados.
- **Uso e proveniência:** fonte de cada campo, data de atualização, licença/condições de uso, limitações e responsável pela confirmação.

Os atributos cartográficos públicos não substituem essas informações operacionais ou de engenharia. Nenhuma característica recebida ou validada de operadores é presumida nesta página.

## 3. Conectividade geográfica

Conectividade geográfica descreve relações espaciais que podem ser detectadas após validação de CRS, qualidade posicional, continuidade e topologia. Interseções, proximidade ou sobreposição em uma visualização são indícios para revisão, não prova de conexão física. Distância em linha reta também não equivale à distância percorrida pela rede.

Antes de criar conexões, validar geometrias, referências espaciais, lacunas, duplicidades e continuidade. Regras e tolerâncias precisam ser documentadas por modal; ausência de informação não deve gerar ligação automática.

## 4. Conectividade operacional

Uma ligação operacional exige evidência de acesso e possibilidade de movimentação: situação de operação, autorização, capacidade, compatibilidade de equipamentos, janelas, restrições e condições de transferência. Uma via próxima a um terminal ou duas linhas que se cruzam não estabelecem, por si, conexão operacional.

Separar explicitamente o estado da infraestrutura (existente, autorizada, planejada, histórica ou desconhecida) da disponibilidade para o cenário estudado. Essas informações podem depender de operadores ou fontes que não são públicas.

## 5. Nós, arestas e transferências

Nós podem representar origens, destinos, terminais, pátios, portos, estações, instalações e pontos de transferência. Arestas representam segmentos com atributos modais e direção, quando conhecida. Conexões intermodais devem registrar o tipo de transferência, acesso real, evidência, equipamento e capacidade, quando disponíveis.

| Elemento | Registro mínimo | Verificação |
|---|---|---|
| Nó | ID estável, tipo, geometria, fonte e modalidade | Unicidade e existência física/operacional |
| Segmento | ID, nós inicial/final, geometria, comprimento e atributos modais | Continuidade, direção e topologia |
| Conexão intermodal | Nós, tipo de transferência e evidência | Acesso, terminal e capacidade de transferência |
| Restrição | Tipo, valor, unidade, escopo, período e fonte | Regra verificável e tratamento de ausências |
| Custo de aresta | Métrica, unidade, componentes e versão da premissa | Consistência dimensional e ausência de dupla contagem |

## 6. Restrições técnicas e territoriais

| Família | Exemplos a avaliar |
|---|---|
| Geométricas | Comprimento, continuidade, interseções e qualidade posicional |
| Operacionais | Capacidade, disponibilidade, velocidade, janelas e restrições de operação |
| Técnicas | Diâmetro, pressão, equipamento e compatibilidade do fluido |
| Territoriais | Áreas protegidas, uso do solo, declividade, travessias e ocupação urbana |
| Regulatórias | Faixas de domínio, autorizações, normas e servidões |
| Segurança | Áreas de risco, receptores e requisitos de integridade |

Cada restrição deve ter fonte, unidade, escopo espacial e temporal e regra explícita de tratamento. Não preencher lacunas silenciosamente nem usar variáveis de unidades incompatíveis.

## 7. Matriz comparativa de parâmetros modais

| Modal | Parâmetros necessários | Estado e limites da evidência |
|---|---|---|
| Dutoviário | Pressão e condições de transporte; compressão/condicionamento; características físicas; requisitos de integridade, operação e autorização | Camada EPE oferece alguns atributos cartográficos, mas não capacidade disponível, integridade ou compatibilidade com CO₂. |
| Rodoviário | Veículo e capacidade; acondicionamento/pressurização; consumo energético; pedágios; custos operacionais; restrições e limitações de rota | Dados de veículos, operação, custos e restrições específicas do transporte ainda precisam ser obtidos. |
| Ferroviário | Composição ferroviária; quantidade/capacidade dos vagões; carregamento e descarga; terminais, pátios e transbordos; restrições operacionais e custos | Camadas de linhas/terminais são referências geográficas; não comprovam circulação, capacidade ou acesso operacional. |
| Aquaviário e marítimo | Embarcação e capacidade; armazenamento/acondicionamento; operações portuárias; terminais e transbordos; condições de navegação, calado e restrições | Camadas de hidrovias, eclusas e portos não informam, por si, navegabilidade atual, janela operacional ou adequação dos equipamentos. |

As linhas acima definem dados necessários para estudos futuros. Valores sem fonte ou sem unidade/referência não devem ser usados para classificar ou ranquear alternativas.

## 8. Formação e avaliação de rotas candidatas

O fluxo proposto é preparar e validar geometrias, estabelecer regras de conectividade por modal, construir nós/arestas com IDs rastreáveis, aplicar restrições com proveniência e então gerar alternativas. Distância geométrica, distância na rede, tempo e custo são métricas distintas; uma função objetivo deve definir unidades, componentes e tratamento de penalidades.

Dijkstra, A*, caminhos k-mais-curtos ou otimização são opções a avaliar somente depois de especificados o modelo de rede, os pesos, as restrições e os casos de validação. Nesta versão não há algoritmo de roteamento implementado. Uma **rota candidata** resultante de um método futuro não será uma rota operacional ou tecnicamente validada sem verificação independente.

Casos de teste necessários incluem segmentos desconectados que não formam rota, interseções sem conexão comprovada, restrições incompatíveis tratadas segundo regra aprovada e reprodutibilidade dos custos/distâncias acumulados com rastreio das fontes.

Quando dados e métodos forem aprovados, a comparação poderá considerar distância e tempo pela rede, capacidade, requisitos de acondicionamento e energia, terminais e transferências, disponibilidade/resiliência, custos, emissões e riscos. Para que alternativas sejam comparáveis, devem compartilhar origem, destino, demanda, composição do fluido, horizonte e fronteiras do sistema; a simples presença dos modais no mapa não fornece essas condições.

## 9. Critérios de compatibilidade com CO₂

A compatibilidade não pode ser inferida da geometria, do modal ou de atributos públicos isolados como diâmetro e pressão. A avaliação requer composição e fase da corrente, condições de pressão/temperatura, propriedades, materiais, integridade, equipamentos, capacidade, operação, segurança, autorização e requisitos de transferência, com fontes e estudos próprios.

Para gasodutos, dados sobre material, espessura, soldas, inspeções e histórico operacional podem ser necessários para avaliar conversão ou requalificação; a informação geográfica pública não substitui engenharia nem consulta ao operador. Os mesmos princípios de avaliação específica se aplicam a equipamentos e instalações rodoviários, ferroviários e aquaviários.

## 10. Limitações metodológicas e estado do projeto

O Explorador representa camadas e cenários locais, mas não constrói uma rede topológica, valida conectividade, calcula rotas, determina disponibilidade ou estima custos. A qualidade e a atualização das fontes variam e ainda exigem auditoria individual. Cenários locais são rascunhos, não resultados analíticos.

O desenvolvimento deve avançar por gates de evidência: inventário e metadados; avaliação de geometria, atributos e licença; baselines de fluido e ativos rastreáveis; regras de rede e casos de teste; método econômico com unidades e ano-base; e somente então cálculo e validação de alternativas. Dados brutos devem ser preservados, unidades e CRS declarados e premissas registradas. Decisões metodológicas relevantes devem ser documentadas e revisadas; uma tela ou camada visual não substitui validação dos dados ou do método.

## 11. Documentos de referência e resultados

A metodologia completa (dados, oferta, superfície de custo, corredores, grafo, custos, otimização, motor no navegador e interface) está em [METHODOLOGY.md](https://github.com/DougzSO/GeoINFRA/blob/main/docs/METHODOLOGY.md), em inglês. Os documentos abaixo, em português, são curtos e seus números são gerados pelo motor (`scripts/build_results_summary.py`), não escritos à mão.

- [Estudo de caso de São Paulo](https://github.com/DougzSO/GeoINFRA/blob/main/docs/case-studies/sp.md) e [resultados gerados](https://github.com/DougzSO/GeoINFRA/blob/main/docs/results/sp.md).
- [Estudo de caso do Espírito Santo](https://github.com/DougzSO/GeoINFRA/blob/main/docs/case-studies/es.md) e [resultados gerados](https://github.com/DougzSO/GeoINFRA/blob/main/docs/results/es.md).
- [Briefing para reunião](https://github.com/DougzSO/GeoINFRA/blob/main/docs/BRIEFING.md).

Os resultados indicam data, commit e hash dos parâmetros; o custo é de triagem e não inclui o que cada documento lista como "não incluído".
