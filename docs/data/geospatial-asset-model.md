# Modelo canônico de fontes, camadas e ativos geoespaciais

## Entidades

```text
Source (instituição/origem) 1 ───── N Layer/Dataset (serviço/conjunto)
Layer/Dataset 1 ─────────────────── N Asset (feição individual)

Asset ≠ Node ≠ Edge ≠ Route
```

- **Source** identifica uma instituição ou origem de dados. Produtor e
  publicador podem ser diferentes ou não estar confirmados.
- **Layer/Dataset** identifica um endpoint e conjunto específico, incluindo ID
  nativo da camada, modalidade, geometria/CRS publicados, versão, datas,
  licença, acesso e evidências.
- **Asset** identifica uma feição individual e conserva a relação com sua
  fonte, camada e identificador nativo. Uma feição do mapa não é,
  automaticamente, um ativo operacional.

Esta etapa não cria nós, arestas, redes, conectividade nem rotas.

## Catálogo legado e adaptação incremental

`site/data/catalog/sources.yaml` continua como catálogo institucional e de
camadas para preservar os 35 IDs, campos e consumidores atuais. O campo
opcional `record_kind` distingue `source_portal` de `layer_dataset`; na ausência
do campo, o registro legado é interpretado como camada/conjunto.

`build_catalog_entities` adapta o YAML em memória:

- cada `short_name` existente gera um `source_id` estável no formato
  `source:<slug>`;
- `source_id` do registro YAML continua sendo o `layer_id`;
- os dados específicos de produtor, publicador e proveniência permanecem no
  objeto da camada, sem forçar um único publicador quando há vários;
- `catalog_metadata` preserva o registro original completo, inclusive campos
  específicos ainda não modelados.

No catálogo atual há 2 registros de portal/descoberta e 33 de
camada/conjunto. Esses 35 registros não são feições nem ativos.

## Identidade de ativos

Um identificador nativo só permite identidade `stable` quando a fonte e a
camada sustentam seu uso e ele não é nulo. O identificador reproduzível é
formado por `source_id`, `layer_id`, `native_id_field`, tipo e valor do
`native_id`, com codificação de componentes:

```text
asset:v1/<source_id>/<layer_id>/<native_id_field>/<tipo>/<valor>
```

`canonical_asset_id` calcula essa composição. A validação de coleções detecta
IDs de ativo e identidades nativas estáveis duplicados. Para IDs ainda não
confirmados, use `identity_status: provisional` ou `unresolved` e prefixos
correspondentes (`provisional:` / `unresolved:`); não derive identidade
permanente de nome ou coordenada.

## Geometria, CRS e qualidade

- `geometry` contém GeoJSON quando a geometria está materializada; `geometry`
  pode ser `null` somente com `geometry_reference` e estado de qualidade
  explícito.
- `source_crs` registra o CRS de origem. `geometry_crs` registra o CRS da
  geometria armazenada e fica nulo se nenhuma geometria foi copiada.
- Uma diferença de CRS exige `geometry_transformation` com CRS de origem,
  destino e método. Não há reprojeção automática.
- A validação verifica estrutura GeoJSON, posições finitas, número mínimo de
  vértices e fechamento de anéis. Ela **não** valida topologia, precisão,
  conectividade ou adequação cartográfica.
- Geometrias nulas, vazias ou estruturalmente inválidas permanecem registradas
  como problema; não são descartadas pelo validador.

`normalized_attributes` só deve conter valor, unidade, definição, campo de
origem e evidência quando isso estiver documentado. Os atributos originais
permanecem em `source_attributes`.

## Maturidade, uso e proveniência

Os campos de validação do ativo reutilizam os estados do catálogo para
metadados, acesso, consulta, integração visual, validação do conteúdo e
validação operacional. `unknown`/`not_assessed` não significa `false`.

`operational_status` permanece nulo enquanto não houver evidência operacional
documentada. Não existe campo booleano presumido para compatibilidade com CO₂.
Uma camada visível ou acessível não comprova qualidade, operação, capacidade,
conectividade ou disponibilidade para transporte.

## Arquivos e validação

- [Schemas Source, Layer/Dataset, Asset e coleção](../../schemas/)
- Catálogo de fontes e camadas: `site/data/catalog/sources.yaml`
- Amostra individual (um registro EPE, sem geometria redistribuída):
  `site/data/catalog/assets.json`
- Módulo e validador: `src/geoinfra/geospatial_assets.py`

Validar o catálogo, amostra, IDs de referência e estados:

```powershell
$env:PYTHONPATH = "src"
python -m geoinfra.cli --validate-assets
```

Validar o catálogo isoladamente:

```powershell
$env:PYTHONPATH = "src"
python -m geoinfra.cli --validate-catalog
```

Executar testes:

```powershell
$env:PYTHONPATH = "src"
pytest -q
```

Para acrescentar um ativo: confirme a fonte e camada no catálogo; preserve ID e
atributos nativos; atribua estado de identidade conforme a estabilidade
comprovada; registre geometria e CRS sem transformação implícita; documente
licença, data de aquisição, evidências e lacunas; execute o validador e os
testes. Não publique bases pesadas nem dados cuja licença não autorize a
redistribuição.

## Limitações e investigação em aberto

A amostra atual tem apenas atributos de uma feição EPE consultada com limite de
um registro; o `OBJECTID` está marcado como provisório, a geometria não foi
solicitada e os atributos não foram normalizados. Ela não é um inventário ou
uma validação operacional. A lista operacional das questões ainda abertas está
em [pending-source-investigations.md](./pending-source-investigations.md).
