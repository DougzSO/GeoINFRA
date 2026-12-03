+++
title = "Rotas e restrições"
description = "Representação de redes, conectividade e restrições técnicas, operacionais e territoriais."
kicker = "MÓDULO 05 · MODELAGEM"
lead = "Construir uma representação de rede que diferencie proximidade geográfica de conectividade logística efetiva."
status = "REQUISITOS E CAMADAS A DEFINIR"
+++

## Representação da rede

A modelagem deverá representar nós, segmentos e conexões. Nós podem representar origens, destinos, terminais, pátios, portos, estações, instalações e pontos de transferência. Segmentos representam trechos de uma infraestrutura com atributos próprios.

A conectividade entre modais deve ser explícita: uma rodovia que passa próxima a um terminal ferroviário, por exemplo, não deve ser conectada automaticamente sem evidência de acesso e possibilidade de transferência.

## Famílias de restrições

| Família | Exemplos de variáveis |
|---|---|
| Geométricas | Comprimento, interseções, continuidade e qualidade posicional |
| Operacionais | Capacidade, disponibilidade, velocidade, janelas e restrições de operação |
| Técnicas | Diâmetro, pressão, capacidade, equipamento e compatibilidade do fluido |
| Territoriais | Áreas protegidas, uso do solo, declividade, travessias e ocupação urbana |
| Regulatórias | Faixas de domínio, autorizações, normas e servidão |
| Segurança | Áreas de risco, proximidade de receptores e requisitos de integridade |

## Fluxo metodológico proposto

1. Preparar e validar a geometria das camadas.
2. Definir regras de conectividade por modal.
3. Construir nós e arestas com atributos e identificadores rastreáveis.
4. Aplicar restrições e registrar a origem de cada regra.
5. Gerar alternativas de rota e avaliar viabilidade técnica.
6. Encaminhar alternativas elegíveis para estimativa de custos e cenários.

## Algoritmos a avaliar

A escolha entre Dijkstra, A*, caminhos k-mais-curtos ou formulações de otimização dependerá do objetivo, da estrutura da rede e dos custos de aresta. Distância geométrica, custo monetário, tempo e penalidades não devem ser misturados sem definição explícita das unidades e da função objetivo.

**Nesta versão:** não há algoritmo de roteamento implementado. A página registra os requisitos a serem transformados em especificação com a equipe.

<!-- GEOINFRA PHASE 3: ROUTING DATA CONTRACT -->

## Contrato mínimo de dados para a rede

Antes de escolher o algoritmo de roteamento, será necessário definir o contrato de dados de nós, segmentos, conexões e restrições.

| Elemento | Campos mínimos a especificar | Validação necessária |
|---|---|---|
| Nó | ID estável, tipo, geometria, fonte e modalidade | Unicidade e existência física/operacional |
| Segmento | ID, nó inicial/final, geometria, comprimento e atributos modais | Continuidade, direção e topologia |
| Conexão intermodal | Nós conectados, tipo de transferência e evidência | Acesso real, terminal e capacidade de transferência |
| Restrição | Tipo, valor, unidade, escopo, período e fonte | Regra verificável e tratamento de ausências |
| Custo de aresta | Métrica, unidade, componentes e versão da premissa | Consistência dimensional e não duplicidade |

## Casos de teste que deverão existir

- Trechos desconectados não podem formar uma rota contínua.
- Uma conexão intermodal não pode surgir apenas porque duas linhas se cruzam no mapa.
- Segmentos com restrição incompatível devem ser excluídos ou penalizados conforme regra aprovada.
- Distância e custo acumulado devem ser reproduzíveis em uma rota de referência.
- Toda rota calculada deve permitir rastrear as fontes e as restrições aplicadas.

**Ainda não há roteamento operacional nesta versão.** A implementação de Dijkstra, A* ou algoritmos k-mais-curtos será decidida após o modelo de rede e a função objetivo serem especificados.
