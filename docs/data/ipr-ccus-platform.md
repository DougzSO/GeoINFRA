# Plataforma GIS CCUS Brasil (IPR/PUCRS): inspeção do Lote 7A

**Consulta:** 13/12/2026. **Alcance:** metadados de 32 camadas e leitura dos
registros de 33 (19.508 registros). Nenhuma camada foi integrada ao mapa ou
validada quanto ao conteúdo.

**Citação institucional:** PUCRS. Instituto do Petróleo e dos Recursos
Naturais. Plataforma GIS CCUS Brasil. Porto Alegre: IPR, 2024.

## Termos de uso

A [página oficial](https://www.pucrs.br/ipr/plataforma-gis-ccus-brasil/) autoriza
a reprodução total ou parcial para fins não comerciais, com referência à fonte.
Ela não trata explicitamente de redistribuição ou modificação, declara que os
dados vêm de fontes públicas sem garantia de exatidão ou completude e pode mudar
a qualquer momento. Os itens ArcGIS têm `licenseInfo` vazio.

Em 13/12/2026 o responsável pelo projeto decidiu que o uso no GeoINFRA é
pesquisa e desenvolvimento não comercial e autorizou consulta, download,
armazenamento local, processamento, derivados, modelagem e visualização no
portal, com a citação acima. Essa é uma decisão do projeto, não uma licença
adicional do IPR. Se houver manifestação de restrição, suspender novas
utilizações e revisar o que foi publicado.

## Serviços

| Serviço | Camadas | Referenciado pela Web Experience oficial |
|---|---:|---|
| `Database_05_set_publico_WFL1` | 179 | Sim (Web Map `2a747db941264d63a55db1fb9de2f3bf`) |
| `Database_08_agosto_publico_WFL1` | 183 | Não |

O `Database_05` é o serviço de referência do projeto. A união dos dois tem 184
camadas, listadas em [ipr-layer-matrix.csv](./ipr-layer-matrix.csv).

## Camadas prioritárias

Metadados de 32 camadas foram coletados sem erro. Todas declaram EPSG:3857 (Web
Mercator), com data de edição 05/09/2025 no serviço, que não é a data de
referência dos dados. Contagens observadas em 13/12/2026:

| Tema | Camada (ID: contagem) |
|---|---|
| Unidades emissoras | 2: 221; 3: 238; 4: 445; 5: 405; 6: 212; 1375: 303 |
| Rede e terminais | 29: 12.527; 365: 396; 319: 942; 37: 138; 33: 195 |
| Dutos | 366 (oleodutos): 347; 367 (gasodutos): 581 |
| Armazenamento e projetos | 47: 9; 50: 72; 885: 72; 1057: 251; 518: 18; 520: 504; 52: 5 |

As contagens coincidem com o número de registros depois baixados.

## Observações que afetam o uso

- **Possível dupla contagem.** As contagens das camadas "Emissões" coincidem com
  as das "Unidades Emissoras" (cimento 100 + fertilizantes 44 + petroquímica 23 +
  refino 18 + siderurgia 36 = 221, camada 2). Tratar como recortes dos mesmos
  registros até comparação por atributos; não somar os dois grupos.
- **Sem identificador nativo.** Os schemas examinados só oferecem `FID`, cuja
  estabilidade é desconhecida.
- **Schema heterogêneo.** Há `CO2_kt` e `CO2_kt_`, `E1_tCO2` e `E1_tCO2e`,
  `UF` e `Estado`. As camadas de biocombustíveis (4 e 7) não têm campo de UF.
- **Unidades, ano-base e método** das emissões não constam do schema.
- **CRS.** Medir distâncias e áreas somente após reprojeção adequada.
- **Armazenamento.** Recursos e reservatórios publicados não são capacidade
  operacional, licenciada ou injetável.

## Snapshot e perfil local

As consultas de contagem e estatística do `/query` responderam HTTP 504 em
13/12/2026, mas a leitura paginada de registros funcionou. O snapshot fica em
`data/raw/ipr_ccus/2026-12-13/` (ignorado pelo Git), com bytes originais,
manifesto, parâmetros e SHA-256 por página. Limites estaduais foram pedidos com
`maxAllowableOffset=0.001` e os polígonos de apoio com `0.005` (graus); rede de
transporte e demais polígonos só com atributos.

Resultado nas 33 camadas: `FID` único e sem nulos; valores ausentes e extensão
em `data/interim/lote7a/ipr-layer-profile.json`. Lacunas relevantes:

| Camada | Campos com ausências |
|---|---|
| Gasodutos (581) | `P_Max_Op` 564, `Fonte` 499, `Cap_m3d` 133 |
| Rede de transporte (12.527) | `Municipio` 8.452, `Situacao` 8.452, `Status` 5.007, `UF` 934 |
| Emissoras (2, 3) | `Fonte_CO2` 119 e 231, `Fonte_E` 163 e 221 |
| Campos depletados (504) | `Situacao` 99, `FLUIDO_PRI` 95, `AMBIENTE` 81 |

Muitos emissores têm CO₂ igual a zero (camada 2: 119 de 221; UTE: 308 de 405),
o que deve ser tratado como possivelmente ausente, não como emissão nula.

## Reprodução

```powershell
python scripts/audit_ipr_services.py
python scripts/snapshot_ipr_layers.py
python scripts/compare_pilot_regions.py
```

Um snapshot completo não é baixado de novo. A opção `--aggregates` do primeiro
script continua disponível para quando as estatísticas do servidor voltarem.
