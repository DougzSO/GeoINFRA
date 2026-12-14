# GeoINFRA — Roadmap, backlog e questões em aberto

> Documento histórico. A sequência de implementação vigente está no plano
> metodológico v2 (mantido fora do repositório) e o estado atual em
> [STATUS.md](../../STATUS.md). O conteúdo abaixo não foi atualizado e não indica
> tarefas pendentes.
>
> Situação em 13/12/2026: Lote 9 `[DONE]` (primeiro módulo TTEA); Lote 10A
> `[DONE]` (núcleo LP em redes sintéticas); 10B-0 `[DONE — EVIDÊNCIAS
> LEVANTADAS, COM LACUNAS]`; busca de segunda fonte concluída sem fonte
> qualificada; Lote 10B `[BLOCKED]`.

**Atualização:** 03/12/2026  
**Referência de código:** commit inicial `287e3f7` (M1)  
**Foco de pesquisa:** logística multimodal para CO₂ com contaminantes; primeira aplicação em carbodutos e infraestrutura dutoviária existente.

## 1. Estado consolidado

- M1 — Fundação do repositório, estrutura Python, documentação inicial, portal Hugo e publicação Pages: concluído.
- M2 — Explorador Leaflet com mapa ampliado, navegação por scroll/arraste e camada de gasodutos EPE: protótipo funcional segundo teste local da equipe. Refinamento visual e auditoria técnica continuam.
- Consulta exploratória da camada 55 da EPE: 129 feições observadas na camada e 25 feições salvas como amostra local. A amostra local permanece fora do Git.
- A integração cartográfica não equivale a homologação de qualidade, atualização, licença ou aptidão para CO₂.

## 2. Backlog priorizado

### P0 — Robustez do portal e do mapa

- [ ] Legenda com tipografia legível, swatches claros e layout responsivo.
- [ ] Painel de estado com contraste WCAG adequado em fundos claros e escuros.
- [ ] Testar mapa em desktop, tablet e celular; tela cheia; ResizeObserver; scroll e arraste.
- [ ] Tratar erro de serviço, timeout, ausência de geometrias e camada desativada sem esconder o mapa-base.
- [ ] Exibir proveniência, data da última verificação e distinção entre dados de fonte e dados derivados.
- [ ] Corrigir e testar links internos de todas as páginas.

### P1 — Auditoria da camada EPE

- [ ] Registrar resposta real dos metadados e operação `/query` em evidência reproduzível.
- [ ] Confirmar os 129 registros, identificadores, campos, nulos e geometrias vazias.
- [ ] Verificar se a extensão declarada corresponde aos comprimentos geométricos e quais diferenças são esperadas.
- [ ] Inspecionar continuidade, duplicidade, topologia e categorias.
- [ ] Confirmar significado e unidade de `P_Max_Op`, `Diam_Pol_x` e `COMPRIM_KM`.
- [ ] Identificar data de referência, periodicidade e histórico de atualização.
- [ ] Verificar licença, atribuição e permissões para redistribuição.
- [ ] Registrar lacunas de engenharia: material, espessura, soldas, idade, inspeções, capacidade disponível, integridade e histórico operacional.

### P2 — Fontes multimodais

- [ ] ANP: reproduzir o endpoint/camada exata testada por Diogo; separar GeoMaps de arquivos regulatórios.
- [ ] INFRA S.A.: auditar individualmente as camadas rodoviárias, ferroviárias, aquaviárias, portuárias e dutoviárias.
- [ ] DNIT: localizar edição vetorial vigente do SNV e dicionário de dados.
- [ ] ANTT: verificar linhas, pátios, situação operacional, operador, bitola e dados de rede.
- [ ] ANTAQ: verificar instalações portuárias, terminais, travessias e vias economicamente navegadas.
- [ ] ANA: utilizar hidrografia como contexto, sem classificá-la automaticamente como hidrovia navegável.
- [ ] Para cada fonte, registrar produtor original, publicador, data, cobertura, CRS, geometria, formato, atributos, paginação, licença e qualidade.

### P3 — Baselines do fluido e dos modais

- [ ] Definir composição(ões) de CO₂ com contaminantes e fontes de referência.
- [ ] Selecionar propriedades, equação de estado/correlação e envelope de fase aplicável.
- [ ] Definir pressão, temperatura, vazão, origem/destino e horizonte dos cenários.
- [ ] Listar requisitos técnicos de dutos e estações para fase gasosa e densa.
- [ ] Definir parâmetros operacionais comparáveis para transporte rodoviário, ferroviário e aquaviário.
- [ ] Separar requisitos confirmados, premissas, faixas e dados ausentes.

### P4 — Rede, rotas e restrições

- [ ] Definir schema de nós, segmentos, conexões intermodais e restrições.
- [ ] Projetar identificadores estáveis e proveniência por feição.
- [ ] Definir critérios de conectividade: cruzamento geométrico não implica conexão operacional.
- [ ] Identificar restrições geométricas, técnicas, operacionais, territoriais, regulatórias e de segurança.
- [ ] Definir função objetivo e unidades antes de escolher Dijkstra, A* ou k-mais-curtos.
- [ ] Criar casos de teste de rede conectada, desconectada e intermodal.

### P5 — CAPEX, OPEX e cenários

- [ ] Definir unidade funcional e fronteiras da cadeia logística.
- [ ] Identificar fontes para tubulação, obras, estações, terminais, veículos, vagões, embarcações e transbordo.
- [ ] Definir ano-base, moeda, normalização regional e índices de atualização.
- [ ] Separar implantação, operação, manutenção, reposição, energia e armazenamento.
- [ ] Definir horizonte, taxa de desconto e utilização de capacidade.
- [ ] Planejar sensibilidade e incerteza sem atribuir distribuições sem evidência.

### P6 — MVP integrado

- [ ] Construir cenários com origens, destinos, demanda e composição de fluido aprovados.
- [ ] Comparar alternativas modais sob premissas consistentes.
- [ ] Apresentar rota, restrições, custos, incertezas e fontes de cada resultado.
- [ ] Validar cenários com o pesquisador, Diogo e demais responsáveis.
- [ ] Documentar limitações e domínio de validade do MVP.

## 3. Decisões que precisam ser discutidas com a equipe

1. Quais origens, destinos e cadeias industriais devem compor os cenários representativos?
2. Qual composição de CO₂ contaminado será o baseline e quais contaminantes serão variáveis de sensibilidade?
3. O modelo deverá cobrir apenas transporte ou também condicionamento, compressão, liquefação, armazenamento intermediário e transferência?
4. Quais modos estarão obrigatoriamente no MVP e quais podem ser etapas futuras?
5. O objetivo principal será custo, tempo, energia, emissões, robustez operacional ou uma combinação multiobjetivo?
6. Quais informações de ativos podem ser obtidas de fontes públicas e quais dependerão de operadores ou parceiros?
7. Qual granularidade espacial e temporal será suficiente para a decisão?
8. O portal será apenas público e demonstrativo ou também hospedará a aplicação de simulação em ambiente controlado?

## 4. Critério de maturidade de cada fonte

| Estado | Critério mínimo |
|---|---|
| Identificada | Portal, arquivo ou endpoint localizado |
| Metadados consultados | Esquema, geometria, CRS e operações examinados |
| Acesso testado | Requisição reproduzível retorna resposta válida |
| Integrada ao mapa | Geometrias carregadas e proveniência exibida |
| Auditada | Qualidade, semântica, atualização e licença avaliadas |
| Apta a um uso | Atende a requisitos específicos e tem aprovação técnica |

## 5. Regra de governança

Não promover uma fonte, parâmetro, rota ou estimativa a estado validado sem evidência rastreável. Preservar os dados originais, documentar transformações, não publicar cópias de terceiros sem verificar termos de uso e não inferir aptidão para CO₂ apenas pela existência de gasoduto de gás natural.
