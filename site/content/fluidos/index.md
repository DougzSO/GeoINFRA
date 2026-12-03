+++
title = "Fluidos e especificações"
description = "Caracterização do CO₂ e de suas misturas para avaliar condições técnicas de transporte."
kicker = "MÓDULO 01 · PROPRIEDADES"
lead = "Organizar composição, contaminantes e condições termodinâmicas como dados de entrada para a avaliação logística."
status = "ESCOPO INICIAL DEFINIDO · PARÂMETROS A CONSOLIDAR"
+++

## Foco inicial: CO₂ com contaminantes

O primeiro conjunto de cenários considera o transporte de CO₂ contendo contaminantes, com atenção a duas condições de interesse: fase gasosa e fase densa. A composição da mistura e as condições de operação influenciam propriedades físicas, requisitos de acondicionamento, integridade dos materiais e segurança.

Nesta etapa, o portal registra as categorias de informação que deverão ser especificadas. Ainda não há uma composição padrão ou um envelope operacional aprovado pela equipe.

## Grupos de parâmetros a levantar

| Grupo | Informações necessárias | Uso no projeto |
|---|---|---|
| Composição | Fração molar de CO₂ e de cada contaminante | Definição da mistura de referência |
| Estado termodinâmico | Pressão, temperatura, fase e propriedades relevantes | Avaliação das condições de transporte |
| Impurezas | Água, nitrogênio, oxigênio, hidrogênio, metano, compostos sulfurados e outros componentes aplicáveis | Compatibilidade, corrosão, comportamento de fases e especificação |
| Vazão | Vazão mássica ou volumétrica e perfil temporal | Dimensionamento e comparação de alternativas |
| Condições de contorno | Pressão e temperatura na origem e no destino | Integração com captura, transporte e armazenamento/uso |
| Segurança | Limites, cenários de falha e requisitos de monitoramento | Análise de risco e restrições operacionais |

## Questões para definição com a equipe

- Quais composições de CO₂ contaminado serão adotadas como baselines?
- Os cenários representarão correntes de captura específicas ou misturas genéricas?
- Quais contaminantes serão obrigatórios e quais serão tratados como análise de sensibilidade?
- Quais faixas de pressão, temperatura, vazão e distância serão consideradas?
- O modelo deverá representar transições de fase ao longo do percurso ou trabalhar com envelopes operacionais predefinidos?

## Referências técnicas a avaliar

A seleção de normas, artigos e propriedades deve ser registrada com edição, escopo e fonte. A ISO 27913:2024 é uma referência a avaliar para sistemas de transporte dutoviário de CO₂. A escolha de equações de estado, correlações e limites de impureza depende da composição e dos cenários aprovados pela equipe.

**Regra de modelagem:** nenhum valor numérico deve ser tratado como requisito do projeto sem fonte rastreável e aprovação metodológica.

<!-- GEOINFRA PHASE 3: FLUID PARAMETER REGISTER -->

## Registro de parâmetros para os baselines

A próxima tarefa é transformar as categorias acima em um registro de parâmetros com unidade, fonte, intervalo de validade e estado de aprovação. Nenhum valor será assumido como baseline antes de validação pela equipe.

| Parâmetro | Unidade/representação esperada | Por que é necessário | Situação |
|---|---|---|---|
| Fração molar de CO₂ | % mol ou fração molar | Definir a composição da corrente | A definir |
| Contaminantes individuais | % mol ou ppm, conforme componente | Avaliar propriedades, corrosão e envelope de fase | A definir |
| Pressão de entrada/saída | bar ou MPa, explicitando unidade | Condições de contorno e energia de compressão | A definir |
| Temperatura de entrada/saída | °C ou K, explicitando escala | Propriedades e estabilidade de fase | A definir |
| Vazão de projeto | kg/s, t/h ou unidade aprovada | Dimensionamento e comparação | A definir |
| Perfil de demanda | Série temporal e unidade | Utilização e operação dos modais | A definir |
| Propriedades calculadas | Densidade, viscosidade, fator de compressibilidade etc. | Cálculo hidráulico e comparação de fases | Método a selecionar |

**Regra de rastreabilidade:** cada valor deverá apontar para uma fonte, edição, página/tabela ou endpoint, composição a que se aplica, faixa de validade e responsável pela aprovação.

## Decisões técnicas ainda necessárias

- Definir uma ou mais composições de referência para CO₂ contaminado.
- Definir se a fase gasosa e a fase densa serão baselines independentes ou condições alternativas do mesmo cenário.
- Selecionar equação de estado e método de propriedades para as misturas aprovadas.
- Definir como serão tratadas água e impurezas que possam alterar corrosão, formação de fases ou comportamento operacional.
- Definir vazão, pressão, temperatura, origem, destino e horizonte dos cenários representativos.
