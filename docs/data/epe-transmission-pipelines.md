# EPE — Gasodutos de transporte (WEBMAP, camada 55)

**Verificação:** 2026-12-04
**Status GeoINFRA:** estrutura, identificadores e geometrias auditados no snapshot; licença de reutilização não confirmada, portanto ativos e geometrias não são redistribuídos.

## Identificação do serviço

- Instituição: Empresa de Pesquisa Energética (EPE)
- Portal: https://gisepeprd2.epe.gov.br/webmapepe/
- Serviço: `WMS_Webmap_EPE_Data/MapServer/55`
- Endpoint: https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55
- Tipo: ArcGIS MapServer Feature Layer
- Identificador da camada: `55`
- Nome publicado: `Transmission pipelines` / Gasodutos de transporte
- Geometria declarada: `esriGeometryPolyline`
- Referência espacial declarada: `EPSG:4674` (SIRGAS 2000)
- Formatos de consulta declarados: JSON, GeoJSON e PBF
- Limite de registros declarado por consulta: 2.000
- Atribuição indicada: `EPE/DPG/SPG/Gás Natural`
- Serviço ArcGIS REST: https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55?f=pjson
- Metadados do item ArcGIS: https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/info/iteminfo?f=json
- A licença não foi confirmada: `licenseInfo` está vazio/nulo nos metadados do item e da camada. A atribuição/copyright não é, por si só, uma licença de reutilização.

## Campos relevantes identificados

| Campo | Descrição publicada |
|---|---|
| `OBJECTID` | Identificador de objeto |
| `Nome_Dut_1` | Nome do gasoduto |
| `Categoria` | Existente, Previsto, Indicativo ou Autorizado |
| `Diam_Pol_x` | Diâmetro em polegadas |
| `COMPRIM_KM` | Extensão em quilômetros |
| `MUNIC_ORIG` | Município de origem |
| `MUNIC_DEST` | Município de destino |
| `Fontes` | Fonte declarada |
| `P_Max_Op` | Pressão máxima de operação (kgf/cm²) |
| `Transporta` | Transportadora |

## Auditoria reproduzida

Em 04/12/2026, a operação oficial `/query` informou 129 feições. A consulta
completa de atributos e geometrias foi limitada a esse total, abaixo de
`maxRecordCount=2000`, e retornou as 129 feições.

- `OBJECTID_1` é `esriFieldTypeOID` e tem índice `R42_pk` marcado como único.
  Todos os 129 valores foram não nulos e distintos. `OBJECTID`, também inteiro,
  foi não nulo e distinto nos mesmos registros. A persistência de qualquer ID
  entre versões não está documentada; a ingestão usa `OBJECTID_1`, com escopo de
  fonte e camada, e registra essa limitação.
- As 129 geometrias são polilinhas em EPSG:4674: 0 nulas, 0 sem caminhos, 157
  caminhos, 273.737 pares finitos e nenhuma linha com menos de dois vértices.
  O teste é estrutural; não valida topologia, precisão, conectividade ou
  adequação operacional.
- `P_Max_Op` estava ausente em 48 feições e `Transporta` em 8; os demais
  atributos consultados estavam preenchidos. Não foram inferidos valores nem
  normalizados atributos.
- `Fontes` contém 12 referências distintas a origens/documentos. Não foi
  verificada independentemente a relação de cada referência com a geometria.
  A EPE é a instituição publicadora; o produtor original por feição permanece
  não confirmado.

Esta auditoria não prova que 129 registros correspondam a 129 instalações
operacionais distintas. Não cria conexões entre trechos.

## Alternativa triada

A única alternativa examinada foi `antt-trechos-concedidos`: o catálogo registra
licença CC BY conforme metadado CKAN, mas o recurso tem 434 linhas tabulares,
nenhuma geometria e nenhuma chave espacial estável confirmada. Portanto, não
serve para materializar ativos geoespaciais. A evidência existente está na
[auditoria multimodal](./multimodal-source-audit.md) e no
[catálogo](../../site/data/catalog/sources.yaml). Nenhuma outra fonte foi
tentada nesta execução.

## Consulta reproduzível

A rotina `scripts/fetch_epe_transmission_sample.py` consulta `/query`, solicita
uma amostra limitada e grava os arquivos somente em `data/samples/_local/`.
O limite padrão é 25 feições e não representa a camada completa.

```powershell
python scripts/fetch_epe_transmission_sample.py --limit 25
```

## Ingestão canônica e bloqueio de licença

O adaptador específico da EPE delega a conversão GeoJSON → Asset ao módulo
compartilhado `src/geoinfra/ingestion.py`. A CLI exige licença, URL oficial de
evidência e permissões explícitas para o escopo solicitado **antes de qualquer
consulta ao serviço ou leitura de arquivo local**. A avaliação é separada para
processamento, materialização local e redistribuição.

Como a licença segue não confirmada, esta execução não consultou metadados nem
feições no serviço e não leu arquivos de entrada. O comando legado abaixo é
mantido e encerra com `license_not_confirmed`, sem criar a coleção:

```powershell
python -m geoinfra.cli --ingest-epe-assets
```

Auditoria de metadados do serviço é uma operação explícita e separada da
ingestão:

```powershell
python -m geoinfra.cli --audit-source epe-gasodutos-transporte
```

Uma entrada local só é lida após o mesmo preflight de licença:

```powershell
python -m geoinfra.cli --ingest-source epe-gasodutos-transporte `
  --input-geojson caminho\para\arquivo-autorizado.geojson `
  --scope local_materialization `
  --report-json caminho\para\relatorio.json
```

Após confirmação documental das condições de uso, registre o nome da licença,
a URL de evidência e as permissões por escopo em
`site/data/catalog/sources.yaml`. A coleção fica em
`data/samples/_local/`; não é publicada automaticamente. Não altere a amostra
ilustrativa do portal sem nova revisão.

Na revisão de 04/12/2026, a página oficial de dados abertos da EPE consultada
(`https://www.epe.gov.br/pt/acesso-a-informacao/dados-abertos`) respondeu HTTP
404. Isso não comprova nem nega uma licença. O item ArcGIS e a camada continuam
com `licenseInfo` vazio/nulo; atribuição/copyright não substitui autorização de
transformação ou redistribuição. O próximo passo é solicitar à EPE, como
custodiante/publicadora, o termo aplicável à camada 55 e uma resposta explícita
sobre processamento, armazenamento local e publicação de derivados.

Permanecem pendentes: data de referência e frequência; estabilidade temporal
do OID; confirmação do produtor original e das origens por feição; semântica dos
atributos; topologia; licença e permissões de reutilização. Não inferir material,
espessura, integridade, capacidade disponível ou aptidão para CO₂.

## Interpretação para o projeto

A camada é uma base de triagem espacial de gasodutos de transporte de gás natural. Ela pode apoiar a localização de corredores e a formulação de perguntas sobre infraestrutura existente. Não é uma base de carbodutos e não demonstra que qualquer ativo possa ser convertido para transportar CO₂.
