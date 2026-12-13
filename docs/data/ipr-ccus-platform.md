# Plataforma GIS CCUS Brasil (IPR/PUCRS): inspeção do Lote 7A

**Consulta:** 13/12/2026. **Alcance:** metadados e contagens. Nenhuma feição ou
geometria foi materializada, e nenhuma camada foi integrada ou validada.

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

Essas contagens vêm de uma única consulta e não foram repetidas, pelo bloqueio
descrito abaixo.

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

## Bloqueio: consultas de agregados

Na tarde de 13/12/2026 o endpoint `/query` passou a levar cerca de 60 s e a
responder HTTP 504 na maior parte das chamadas, inclusive em camada de 9 pontos,
enquanto os metadados respondiam em menos de 1 s. Ficaram pendentes: unicidade de
ID, extensão, valores ausentes e contagem por UF. Reexecutar quando o serviço se
recuperar:

```powershell
python scripts/audit_ipr_services.py --aggregates
```

O coletor grava cache em `data/interim/lote7a/cache` (ignorado pelo Git), retoma
de onde parou e interrompe as consultas após três falhas seguidas. Apague o
cache para forçar nova coleta.
