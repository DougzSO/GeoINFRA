# ANP — camada de poços no explorador GeoINFRA

**Fonte:** ANP / GeoServer `BD_ANP:POCOS_SIRGAS`  
**WMS:** `BD_ANP:Pocos_Publicos`  
**Endpoint WFS:** https://gishub.anp.gov.br/geoserver/BD_ANP/ows  
**Portal:** https://geomaps.anp.gov.br/  
**Verificação local:** 2026-12-03

## Auditoria dos dados

- 31.348 registros no DBF e 31.348 geometrias Point no SHX.
- CRS declarado no PRJ: SIRGAS 2000, EPSG:4674.
- 30.607 valores `Público` e 135 valores `Publico`; após normalização Unicode,
  ambos representam 30.742 candidatos públicos.
- 606 registros `Confidencial` foram identificados na cópia auditada.
- 27.235 valores de `POCO` tiveram correspondência nominal 1:1 com
  `Nome_poço_anp` no CSV de situação; a relação é diagnóstica, não uma junção
  permanente.
- `CADASTRO` é o identificador permanente descrito pela ANP, mas a auditoria
  encontrou 9 valores duplicados (14 registros excedentes). Preservar todos os
  registros e investigar esses casos antes de usá-lo como chave única.

## Integração cartográfica vigente

- O WMS `BD_ANP:Pocos_Publicos` usa o estilo publicado pela ANP. O GeoINFRA não
  envia `SLD_BODY` personalizado para essa camada.
- O WFS `BD_ANP:POCOS_SIRGAS` é consultado em todas as escalas do mapa.
- A aplicação filtra no cliente as feições cuja titularidade, após normalização,
  corresponde a `PUBLICO`.
- Os pontos WFS são coloridos segundo cinco classes de situação. As demais
  situações aparecem em cinza neutro na visualização geral.
- O dropdown possui seis opções: todas as situações e as cinco classes
  destacadas.
- O WMS é uma camada complementar com simbologia própria da ANP; não se deve
  pressupor que reproduza as cores aplicadas aos pontos WFS.
- `scripts/probe_anp_wfs.py` testa separadamente o schema e o filtro CQL
  server-side. Esse teste não descreve o filtro usado pelo mapa, atualmente
  aplicado no cliente.

**Limitação importante:** filtro client-side controla somente o que é desenhado.
Ele não é uma barreira de controle de acesso nem impede, por si só, que atributos
de outras feições sejam transferidos ao navegador. A disponibilidade e o
escopo de dados entregues pelo WFS devem ser confirmados com a ANP antes de
tratar a filtragem visual como proteção de dados.

## Limitações de interpretação

- A camada representa poços de exploração e produção, não fontes de CO2.
- `SITUACAO=INJETANDO` não comprova injeção de CO2; pode referir-se a outros
  fluidos ou finalidades.
- Campos, operadores e categorias não substituem uma análise de capacidade,
  integridade, licença, fluido injetado ou adequação para armazenamento.
- O mapa é um inventário espacial, não um modelo de rede ou roteador.
- A consulta WFS no navegador depende da disponibilidade do serviço e de CORS.
  Em caso de falha, a camada WMS continua sendo a representação cartográfica
  disponível, sem os atributos interativos fornecidos pelo WFS.

## Referências

- ANP, metadados do Shapefile de Poços e tabela de campos.
- ANP, Acervo de Dados e GeoMapsANP.
- GeoServer, documentação WFS: `application/json`, BBOX e `cql_filter`.