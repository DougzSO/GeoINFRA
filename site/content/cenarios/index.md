+++
title = "Construtor de cenários"
description = "Prepare rascunhos logísticos locais e organize premissas técnicas, de fluido e econômicas com evidências rastreáveis."
kicker = "CENÁRIOS LOGÍSTICOS"
lead = "Registre origens, destinos, correntes de CO₂, modais candidatos e premissas sem antecipar resultados não validados."
status = "RASCUNHOS LOCAIS · SEM CÁLCULO OU SIMULAÇÃO"
scenarioPage = true
aliases = ["/fluidos/", "/custos-cenarios/"]
+++

## 1. Construção de cenários

{{< scenario-builder >}}

O construtor permite gerar, importar e exportar JSONs e manter uma biblioteca local no navegador. Os rascunhos e registros de execução ficam no IndexedDB deste navegador; não são enviados a um servidor nem sincronizados entre computadores. Exporte os arquivos para compartilhar ou manter cópias de segurança.

## 2. Caracterização do fluido e composição

O foco inicial é CO₂ com contaminantes, considerando como possibilidades de estudo as fases gasosa e densa. A composição e as condições de operação afetam propriedades físicas, comportamento de fases, integridade de materiais, acondicionamento e segurança. Não há composição padrão nem envelope operacional aprovado no projeto.

| Grupo de informação | Dados a especificar | Situação |
|---|---|---|
| Composição | Fração molar de CO₂ e de cada contaminante, por componente | Registrar em mol/mol ou % mol |
| Impurezas | Água, N₂, O₂, H₂, CH₄, compostos sulfurados e outros aplicáveis | Para ppm, declarar se a base é molar, mássica ou volumétrica |
| Pressão e temperatura | Condições de origem, destino e transporte | Registrar pressão em bar ou MPa e temperatura em °C ou K |
| Vazão | Valor, perfil temporal e representação | Para vazão mássica, registrar kg/s, t/h ou unidade aprovada; para vazão molar/volumétrica, declarar unidade e base. Volume padrão exige condições de referência |
| Fase e propriedades | Densidade, viscosidade, fator de compressibilidade e propriedades de fase | Dados ou método de cálculo ainda não selecionados |
| Segurança | Limites, falhas e requisitos de monitoramento | Avaliação específica necessária |

Não converter ou comparar ppm sem conhecer a base, nem comparar vazões volumétricas referidas a condições padrão diferentes. Registrar também a composição completa, a origem dos dados e as condições em que foram medidas ou estimadas.

O comportamento termodinâmico depende da composição e das condições de operação. A equação de estado, as correlações de propriedades e os limites admissíveis de impurezas precisam ser selecionados e justificados para cada aplicação. O protótipo não calcula propriedades, transições de fase ou envelopes operacionais; esses itens são dados a obter ou métodos futuros a especificar.

A seleção de normas, propriedades e modelos deve registrar edição, escopo e fonte. A ISO 27913:2024 é uma referência a avaliar para sistemas dutoviários de CO₂; sua aplicação ao projeto ainda não foi aprovada.

Questões ainda abertas incluem se as fases gasosa e densa serão baselines independentes ou alternativas; se as misturas representarão correntes de captura específicas ou composições genéricas; quais contaminantes serão obrigatórios ou variáveis de sensibilidade; quais faixas de pressão, temperatura, vazão e distância serão estudadas; e se a análise representará transições de fase ao longo da rota ou envelopes operacionais definidos.

## 3. Premissas técnicas e operacionais

Cada cenário deve documentar origem e destino identificáveis, área de estudo, fase/composição, vazão, período de referência, modais candidatos e restrições. Coordenadas selecionadas no mapa são pontos de referência: a ferramenta não geocodifica, não faz snap à infraestrutura e não valida acesso ao ativo.

Antes de avaliar um cenário, registre:

- composição e fase da corrente, com fonte e condições de validade;
- vazão, unidade, horizonte e perfil de demanda;
- nós ou instalações de origem e destino e evidência de sua identificação;
- situação existente, autorizada, planejada ou histórica de cada infraestrutura;
- disponibilidade operacional, capacidade, restrições e necessidade de transbordo, quando comprovadas;
- premissas com unidade, fonte, ano-base, escopo e responsável pela aprovação.

O formulário oferece campos para anotações de composição e restrições. Preenchê-los não converte as informações em parâmetros validados nem associa automaticamente os pontos a uma rede.

## 4. Premissas econômicas e indicadores

Não há valores de CAPEX/OPEX ou método de normalização aprovado. A estrutura abaixo indica categorias a pesquisar, não estimativas:

| Componente | Itens de CAPEX a investigar | Itens de OPEX a investigar |
|---|---|---|
| Dutoviário | Tubulação, direito de passagem, obras, estações, válvulas e terminais | Energia, inspeção, manutenção, operação e integridade |
| Rodoviário | Veículos/equipamentos, instalações e terminais | Combustível/energia, equipe, manutenção, pedágio e operação |
| Ferroviário | Vagões, terminais, pátios e equipamentos | Tração, pessoal, manutenção, tarifas e movimentação |
| Aquaviário | Embarcações, terminais, equipamentos e armazenagem | Combustível/energia, tripulação, manutenção, taxas e movimentação |
| Transferência | Sistemas de carga/descarga, conexões e armazenagem intermediária | Energia, perdas operacionais, pessoal e manutenção |

Os indicadores que uma análise futura poderá comparar são:

| Indicador | Base a declarar | Estado no GeoINFRA |
|---|---|---|
| CAPEX total e específico | Custo total e por unidade de capacidade, com fronteira e escala definidas | Não calculado; sem valores validados |
| OPEX anual e por unidade transportada | Componentes incluídos, período, unidade funcional e nível de utilização | Não calculado; sem valores validados |
| Custo nivelado | Unidade funcional, horizonte e taxa de desconto | Método e entradas pendentes |
| Custo total no horizonte | Implantação, operação, reposições e encerramento, quando aplicável | Não calculado |
| Energia e emissões operacionais | Consumo por unidade funcional e fronteira de emissões | Não calculadas; método e dados pendentes |
| Sensibilidade à demanda | Níveis/perfis de demanda e utilização da capacidade | Cenários quantitativos pendentes |
| Incerteza | Distribuições ou intervalos rastreáveis; Monte Carlo somente quando justificável | Não implementado |

Para cada valor, registrar moeda de referência, ano-base, índice de atualização e respectivo período-base, taxa de câmbio com data e fonte, além de indicar se o valor é nominal ou real. Comparações também exigem uma unidade de capacidade ou atividade consistente (por exemplo, capacidade instalada, massa transportada ou massa-distância), fronteira do sistema, região, escala, vida útil e fonte rastreável.

O registro de premissas econômicas do projeto define campos para valor, unidade, limites sustentados pela fonte, moeda, ano, geografia, tecnologia, proveniência e método. Os CSVs de premissas são templates sem valores preenchidos; não há benchmarks aprovados de CAPEX/OPEX nesta etapa. Não tratar campo vazio como zero. Custos de energia, pessoal, manutenção, tarifas, pedágios, disponibilidade, capacidade, sazonalidade, utilização, crescimento da demanda e cronograma precisam de evidência específica. Sensibilidade e simulação de Monte Carlo são opções metodológicas futuras, não cálculos disponíveis no construtor.

## 5. Limitações e requisitos de validação

O construtor registra rascunhos; não calcula rotas, viabilidade física, propriedades do fluido, CAPEX, OPEX ou desempenho. Não simula transporte e não valida infraestrutura para CO₂. A presença de uma modalidade ou de um ponto no mapa não demonstra conexão física, disponibilidade operacional, capacidade, autorização ou compatibilidade.

Antes de qualquer análise, parâmetros e evidências precisam ser aprovados para o uso específico. Métodos de propriedades, compatibilidade de materiais, critérios de segurança, regras de conectividade, fronteiras econômicas e métodos de incerteza permanecem dependentes de fontes e decisões da equipe.
