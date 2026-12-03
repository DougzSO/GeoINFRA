# ANP — Poços georreferenciados e dados operacionais

**Verificação dos metadados:** 2026-12-03  
**Portal:** https://geomaps.anp.gov.br/  
**Página de dados georreferenciados:** https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-georreferenciados-das-bacias-sedimentares-brasileiras  
**Acervo de dados:** https://www.gov.br/anp/pt-br/assuntos/exploracao-e-producao-de-oleo-e-gas/dados-tecnicos/acervo-de-dados

## Fonte geoespacial

A ficha de metadados da ANP identifica o conjunto **Shapefile de Poços** como
informações georreferenciadas dos poços de exploração e produção. O metadado
registra:

- origem: GeoServer WFS;
- camada: `BD_ANP:POCOS_SIRGAS`;
- operação documentada: `GetFeature`;
- formato documentado: `SHAPE-ZIP`;
- URL de referência: `https://gishub.anp.gov.br/geoserver/BD_ANP/ows`;
- parâmetro de consulta publicado: `maxFeatures=40000`;
- fonte institucional: Superintendência de Dados Técnicos (SDT);
- atualização: mensal;
- contato: `consulta_pocos@anp.gov.br`.

A ficha não substitui a inspeção do shapefile. O CRS exato, nomes e tipos dos
campos, geometrias, quantidade de feições efetivamente retornada e eventuais
limitações devem ser confirmados no arquivo `.prj`, `.dbf` e demais componentes.

## Fontes complementares sobre situação e produção

A página ANP **Fase de Desenvolvimento e Produção** informa que a planilha
“Situação de Poços” contém dados básicos de todos os poços perfurados no país,
tanto em exploração quanto em produção, incluindo localização, datas de
perfuração/operação, situação atual e método de elevação. A página indicava
atualização dos dados abertos em 02/12/2026.

URL do CSV consultado em 03/12/2026:

`https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/arquivos-fase-de-desenvolvimento-e-producao/informacoes-sobre-pocos/situacao-pocos-1939-2026.csv`

A ANP também publica produção mensal de petróleo e gás natural por poço, com
informações de volume, campo, bacia, estado, operador e período. A divulgação
tem defasagem declarada de dois meses.

URL descritiva:
https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/producao-de-petroleo-e-gas-natural-por-poco

## Interpretação correta para o GeoINFRA

**Poço não é sinônimo de fonte de CO2.** O shapefile localiza ativos de E&P, mas
não caracteriza automaticamente uma corrente de CO2 capturável nem um destino
adequado de armazenamento.

A classificação deve separar pelo menos:

- poços exploratórios;
- poços produtores;
- poços fechados/abandonados;
- poços injetores (com o fluido injetado ainda a verificar);
- campos e instalações de produção/processamento;
- instalações industriais que podem ter correntes de CO2;
- locais de armazenamento geológico caracterizados e autorizados.

A situação `INJETANDO`, isoladamente, não comprova injeção de CO2. Pode se
referir a outro fluido ou finalidade. Da mesma forma, um poço produtor de
hidrocarbonetos não deve ser tratado como ponto de origem de CO2 sem identificar
a instalação de captura/condicionamento.

## Coleta exploratória local

O utilitário `scripts/fetch_anp_wells.py` baixa (1) um recorte SHAPE-ZIP do WFS
com limite definido pelo usuário e (2) o CSV público de situação de poços. Os
arquivos são gravados em `data/samples/_local/anp_wells/`, pasta ignorada pelo
Git.

Primeiro teste:

```powershell
python scripts/fetch_anp_wells.py --limit 100
```

Após verificar integridade e tamanho, pode-se testar o limite documentado:

```powershell
python scripts/fetch_anp_wells.py --limit 40000
```

O script valida o formato ZIP e registra metadados e hash. Não extrai os arquivos
automaticamente, não altera CRS, não faz junção com o CSV e não publica dados.

## Verificações pendentes antes de integrar ao mapa

1. Conferir arquivos `.shp`, `.shx`, `.dbf`, `.prj` e codificação `.cpg` quando
   disponível.
2. Confirmar CRS, campos, tipos, identificadores e número de feições.
3. Examinar coordenadas inválidas, duplicidades e geometrias ausentes.
4. Identificar a chave adequada para cruzar shapefile e CSV de situação.
5. Separar situação atual, histórico e datas de referência.
6. Verificar licença, atribuição, condições de redistribuição e limites de uso.
7. Só então publicar uma versão GeoJSON comprimida e integrar como camada
   selecionável no mapa.
