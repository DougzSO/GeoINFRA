# EPE — Gasodutos de transporte (WEBMAP, camada 55)

**Verificação de metadados:** 2026-12-03  
**Status GeoINFRA:** metadados consultados; consulta de feições e condições de uso ainda pendentes.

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

## Consulta reproduzível

A rotina `scripts/fetch_epe_transmission_sample.py` consulta a operação `/query`, solicita uma amostra limitada, pede saída GeoJSON em EPSG:4326 e grava os arquivos em `data/samples/_local/`. O limite padrão é 25 feições; não representa necessariamente toda a camada.

```powershell
python scripts/fetch_epe_transmission_sample.py --limit 25
```

## Limitações e verificações pendentes

1. Conferir a resposta real da operação `/query` no ambiente de desenvolvimento.
2. Verificar quantidade total, completude dos atributos, geometrias vazias e topologia.
3. Confirmar a data de referência e a frequência de atualização da camada.
4. Verificar licença, termos de uso e autorização para redistribuir cópias ou amostras.
5. Confirmar a semântica, unidades e qualidade dos atributos com a documentação da EPE.
6. Não inferir material, espessura, integridade, capacidade disponível ou aptidão para CO₂ a partir desta camada.

## Interpretação para o projeto

A camada é uma base de triagem espacial de gasodutos de transporte de gás natural. Ela pode apoiar a localização de corredores e a formulação de perguntas sobre infraestrutura existente. Não é uma base de carbodutos e não demonstra que qualquer ativo possa ser convertido para transportar CO₂.
