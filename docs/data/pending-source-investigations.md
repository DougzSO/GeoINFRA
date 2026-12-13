# Pendências de investigação de fontes geoespaciais

Registro operacional central das questões abertas. Uma estrutura de dados, uma
resposta HTTP ou uma amostra não encerra uma pendência sem a evidência indicada.
Datas abaixo referem-se à última verificação, em 2026-12-04, salvo as seções
que indicam outra data.

Evidências detalhadas do Lote 4 estão em
[multimodal-source-audit.md](./multimodal-source-audit.md). O relatório local
por feição ANTAQ fica em `data/interim/lote4/antaq-audit-report.json` e não é
versionado enquanto a licença específica não for confirmada. Os dados brutos
originais devem permanecer intactos.

## Decisão de materialização — Lote 6B

Nenhum dos três candidatos satisfez os requisitos de autorização para
materialização local e redistribuição; nenhum foi selecionado e nenhum ativo
real ou geometria foi gerado. Os ZIPs brutos ANTAQ não foram baixados novamente,
extraídos ou alterados; apenas os QMDs internos foram lidos para verificar se
traziam termos/licença.

- **EPE, MapServer/55:** 129 polilinhas em EPSG:4674; `OBJECTID_1` é único no
  snapshot, mas a persistência entre versões e o produtor original por feição
  não estão confirmados. Auditoria estrutural anterior encontrou 0 geometrias
  nulas/inválidas e lacunas em `P_Max_Op` (48) e `Transporta` (8). `licenseInfo`
  continua vazio/nulo. A página institucional de dados abertos consultada em
  04/12/2026 respondeu HTTP 404. Processamento, materialização e redistribuição
  permanecem não confirmados. Aquisição via ArcGIS é reproduzível, mas não
  autoriza reutilização.
- **ANTAQ, Instalações Portuárias 2025 e VEN 2022:** os ZIPs oficiais estão
  presentes em `data/raw/lote4/`; a página de Informações Geográficas os lista,
  mas não declara licença específica. Os QMDs têm `<fees>` vazio e não contêm
  termo de licença. O portal exibe CC BY-ND 3.0 para conteúdo do site; não foi
  confirmada sua aplicação aos ZIPs. Se aplicável, não permite redistribuir
  adaptações. Nas auditorias existentes, Instalações tem 1.179 pontos EPSG:4674
  com IDs repetidos/divergências de coordenadas; VEN tem 313 linhas EPSG:4674,
  `idhidrovia` único, mas atributos sem unidades documentadas. Nenhum
  processamento/materialização local ou publicação dos ativos foi feito.
- **DNIT, `vgeo:vw_snv_rod` (202610A):** `GetCapabilities` respondeu HTTP 200
  e listou a camada; `Fees=NONE` e `AccessConstraints=NONE` não são licença.
  A página oficial de conjuntos abertos consultada não identifica esse WFS como
  conjunto licenciado. Evidência anterior registra geometria linear
  EPSG:4674, 343.892 feições gerais e 7.685 na edição filtrada; paginação
  ordenada não foi reproduzida e a semântica de `dt_ini` não está esclarecida.
  Produtor/publicador institucional está identificado, mas os termos de
  processamento, armazenamento derivado e redistribuição não.

Próxima ação para cada custodiante: solicitar o termo aplicável à camada/arquivo
e respostas explícitas para processamento, armazenamento de derivados e
redistribuição. As pendências detalhadas permanecem abertas abaixo. Não tratar
acesso HTTP, copyright, atribuição ou validação de schema como licença.

## ANTAQ — instalações portuárias

### ANTAQ-PORT-COORD-001 — divergências de coordenadas

- **Fonte/camada:** `antaq-instalacoes-portuarias-2025`
- **Descrição/evidência:** 63 dos 1.162 pares tabulares interpretáveis diferem da geometria em mais de 100 m; 30 excedem 1 km e 10 excedem 10 km.
- **Estado / prioridade:** em investigação / alta.
- **Próxima ação:** verificar cada caso com a documentação ou confirmação oficial da ANTAQ, começando pelos desvios maiores.
- **Critério de encerramento:** justificativa rastreável por ocorrência (atributo, geometria, mudança de localização ou inconclusivo) sem alterar silenciosamente os originais.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md), JSON local da auditoria.

### ANTAQ-PORT-COORD-002 — registros 300424 e 300425

- **Fonte/camada:** `antaq-instalacoes-portuarias-2025`
- **Descrição/evidência:** coordenadas tabulares desses dois IDs são quase trocadas entre as geometrias.
- **Estado / prioridade:** em investigação / alta.
- **Próxima ação:** solicitar confirmação à ANTAQ e examinar histórico/identificadores do arquivo.
- **Critério de encerramento:** confirmação documental da relação correta, ou registro explícito como inconclusivo; nenhum ajuste sem evidência.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md), JSON local da auditoria.

### ANTAQ-PORT-ID-001 — identificadores repetidos

- **Fonte/camada:** `antaq-instalacoes-portuarias-2025`
- **Descrição/evidência:** `idi_tuaria=300232` e `cdi_tuaria=BRAM021` aparecem em dois registros associados a ATEM Manaus/TNA ATEM Manaus; `idseq` é zero em todas as feições.
- **Estado / prioridade:** aberta / alta.
- **Próxima ação:** verificar com a ANTAQ se são registros distintos, duplicação, atualização ou relação entre instalações.
- **Critério de encerramento:** regra de identidade e significado dos IDs confirmados por documentação ou resposta oficial.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### ANTAQ-PORT-EXT-001 — feições fora do envelope brasileiro

- **Fonte/camada:** `antaq-instalacoes-portuarias-2025`
- **Descrição/evidência:** 60 pontos estão fora do envelope exploratório `[-75,-35,-25,10]`; 59 são prováveis referências internacionais conforme atributos, e `USMSY` é inconclusivo por nome/tipo discrepantes.
- **Estado / prioridade:** em investigação / média.
- **Próxima ação:** confirmar com a ANTAQ se são instalações legítimas, nós de referência ou erros de registro.
- **Critério de encerramento:** classificação individual apoiada por fonte oficial; o envelope exploratório não deve ser tratado como limite territorial.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md), JSON local da auditoria.

### ANTAQ-PORT-LIC-001 — licença do arquivo

- **Fonte/camada:** ZIP de Instalações Portuárias 2025
- **Descrição/evidência:** a página oficial de Informações Geográficas lista o ZIP, mas não identifica licença específica. O rodapé do portal declara CC BY-ND 3.0 para o conteúdo do site; sua aplicação ao arquivo não foi confirmada. O QMD dentro de `data/raw/lote4/antaq-instalacoes-portuarias-2025.zip` tem `<fees>` vazio e não informa licença.
- **Estado / prioridade:** bloqueada / alta.
- **Próxima ação:** solicitar à ANTAQ autorização específica para processamento local, materialização de geometrias derivadas e redistribuição pública.
- **Critério de encerramento:** termo específico arquivado; avaliar separadamente armazenamento local e compartilhamento. Se CC BY-ND 3.0 for aplicável, não publicar coleção transformada.
- **Referência:** [página oficial de Informações Geográficas](https://www.gov.br/antaq/pt-br/central-de-conteudos/informacoes-geograficas), [CC BY-ND 3.0](https://creativecommons.org/licenses/by-nd/3.0/), [auditoria multimodal](./multimodal-source-audit.md).

## ANTAQ — Vias Interiores Economicamente Navegadas

### ANTAQ-VEN-ATTR-001 — unidades e semântica

- **Fonte/camada:** `antaq-ven-2022`
- **Descrição/evidência:** há campos de velocidade, extensão e profundidade, mas o QMD está vazio e o XLSX não documenta suas unidades.
- **Estado / prioridade:** aberta / alta.
- **Próxima ação:** localizar dicionário de dados oficial ou obter esclarecimento da ANTAQ.
- **Critério de encerramento:** definição, unidade, método e escopo de cada atributo confirmado; caso contrário, mantê-lo não normalizado.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### ANTAQ-VEN-NAV-001 — sazonalidade e navegabilidade atual

- **Fonte/camada:** `antaq-ven-2022`
- **Descrição/evidência:** a edição classifica vias, mas não confirma disponibilidade atual, restrições ou sazonalidade operacional.
- **Estado / prioridade:** aberta / alta.
- **Próxima ação:** identificar fonte oficial atualizada para calado, restrições, janelas sazonais e interrupções.
- **Critério de encerramento:** evidência operacional datada por trecho e escopo, ou limitação formal de uso apenas como referência histórica.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### ANTAQ-VEN-LIC-001 — licença do arquivo

- **Fonte/camada:** ZIP VEN 2022
- **Descrição/evidência:** a página oficial de Informações Geográficas lista o ZIP, mas não identifica licença específica. O rodapé do portal declara CC BY-ND 3.0 para o conteúdo do site; sua aplicação ao arquivo não foi confirmada. O QMD dentro de `data/raw/lote4/antaq-ven-2022.zip` tem campos de licença/fees vazios.
- **Estado / prioridade:** bloqueada / alta.
- **Próxima ação:** solicitar à ANTAQ autorização específica para processamento local, materialização de geometrias derivadas e redistribuição pública.
- **Critério de encerramento:** termo específico arquivado; avaliar separadamente armazenamento local e compartilhamento. Se CC BY-ND 3.0 for aplicável, não publicar coleção transformada.
- **Referência:** [página oficial de Informações Geográficas](https://www.gov.br/antaq/pt-br/central-de-conteudos/informacoes-geograficas), [CC BY-ND 3.0](https://creativecommons.org/licenses/by-nd/3.0/), [auditoria multimodal](./multimodal-source-audit.md).

## DNIT — Sistema Nacional de Viação

### DNIT-SNV-DATE-001 — significado de `dt_ini`

- **Fonte/camada:** `vgeo:vw_snv_rod`
- **Descrição/evidência:** `dt_ini` é `xsd:date`; sua semântica não está documentada no serviço. Para `202610A`, foi observado `2026-10-21`.
- **Estado / prioridade:** aberta / alta.
- **Próxima ação:** localizar dicionário/metadata oficial ou pedir esclarecimento ao DNIT.
- **Critério de encerramento:** significado do campo e sua relação com vigência/atualização confirmados por documentação.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### DNIT-SNV-VERSION-001 — versões e contagens

- **Fonte/camada:** `vgeo:vw_snv_rod`
- **Descrição/evidência:** contagem geral de 343.892 registros; filtro `Versao_SNV='202610A'` retorna 7.685. A segunda contagem é filtrada, não o total da malha. A relação da versão com a data de referência da camada não está confirmada.
- **Estado / prioridade:** em investigação / alta.
- **Próxima ação:** identificar o significado de `Versao_SNV`, o catálogo de versões e a edição atual aplicável.
- **Critério de encerramento:** contagem por edição reproduzível e data de referência/publicação documentada, mantendo separadas as contagens geral e filtrada.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### DNIT-SNV-PAGE-001 — paginação reproduzível

- **Fonte/camada:** `vgeo:vw_snv_rod`
- **Descrição/evidência:** `startIndex` sem ordenação falhou por falta de chave primária; `sortBy=id_snv+A` falhou com `ClassCastException`.
- **Estado / prioridade:** bloqueada / média.
- **Próxima ação:** consultar o DNIT sobre operação/padrão suportado ou serviço oficial alternativo; não baixar a camada inteira sem necessidade.
- **Critério de encerramento:** paginação ordenada reproduzível com consistência entre páginas, ou limitação documentada e alternativa oficial identificada.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### DNIT-SNV-ATTR-001 — atributos e referência temporal

- **Fonte/camada:** malhas rodoviária e hidroviária SNV
- **Descrição/evidência:** vários campos e referências temporais do VGeo não têm dicionário suficiente para afirmar vigência, operação ou restrições.
- **Estado / prioridade:** aberta / média.
- **Próxima ação:** localizar dicionários e metadados oficiais para cada camada e versão.
- **Critério de encerramento:** campos, unidades, referência temporal, administrações abrangidas e limitações documentados por camada.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### DNIT-SNV-LIC-001 — licença e permissões de reutilização

- **Fonte/camada:** `vgeo:vw_snv_rod`, versão observada `202610A`
- **Descrição/evidência:** em 04/12/2026, `GetCapabilities` respondeu HTTP 200 e listou a camada com `Fees=NONE` e `AccessConstraints=NONE`; esses campos descrevem acesso e não estabelecem licença. A página oficial de conjuntos de dados do DNIT consultada não identifica essa camada WFS como conjunto licenciado nem define direitos para transformação ou redistribuição.
- **Estado / prioridade:** aberta / alta (`license_not_confirmed`).
- **Próxima ação:** solicitar ao DNIT/DPP/CGPLAN/COLEP o termo aplicável à camada e autorização explícita para processamento local, armazenamento derivado e redistribuição.
- **Critério de encerramento:** licença/termo oficial vinculado à camada, com permissão por escopo; não materializar ou publicar ativos antes disso.
- **Referência:** [GetCapabilities oficial](https://servicos.dnit.gov.br/dnitgeo/geoserver/ows?service=WFS&version=2.0.0&request=GetCapabilities), [conjuntos de dados abertos do DNIT](https://www.gov.br/dnit/pt-br/acesso-a-informacao/dados-abertos/conjuntos-de-dados), [plano de dados abertos DNIT 2024–2026](https://www.gov.br/dnit/pt-br/acesso-a-informacao/dados-abertos).

## ANTT — ferrovias

### ANTT-GEOM-001 — geometria ferroviária acessível

- **Fonte/camada:** Shapefile da malha ferroviária ANTT / Declaração de Rede 2025
- **Descrição/evidência:** a página oficial lista Shapefile modificado em 06/03/2026 (~26 MB); tentativa anterior retornou 403/ZIP parcial. Não foi repetido download equivalente.
- **Estado / prioridade:** bloqueada / alta.
- **Próxima ação:** identificar alternativa oficial acessível ou solicitar acesso legítimo à ANTT.
- **Critério de encerramento:** obter geometria oficial íntegra, com CRS, schema, contagem, versão e condições de uso confirmados.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### ANTT-GEOM-KEY-001 — chave Declaração de Rede–geometria

- **Fonte/camada:** planilha EFC 2025 e geometria ANTT
- **Descrição/evidência:** `Código`, `Pátio A/B`, `Linha`, segmento e km são candidatos; nenhuma chave comum foi comprovada.
- **Estado / prioridade:** aberta / alta.
- **Próxima ação:** comparar dicionário e campos da geometria quando houver acesso legítimo.
- **Critério de encerramento:** relação validada por chave documentada e cardinalidade verificada; não usar proximidade ou semelhança textual como prova.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### ANTT-FILE-LIC-001 — licença e dicionário

- **Fonte/camada:** Shapefile ferroviário e dicionário de dados ANTT
- **Descrição/evidência:** dicionário anunciado como PDF de 221 KB; teste de download retornou 403. A licença geral exibida na página não confirma termos específicos dos arquivos.
- **Estado / prioridade:** bloqueada / alta.
- **Próxima ação:** obter dicionário e termos diretamente por via oficial acessível.
- **Critério de encerramento:** dicionário arquivado/referenciado e licença específica registrada para cada arquivo.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

## Infra S.A. / ONTL

### INFRA-PROV-001 — produtores e proveniência

- **Fonte/camada:** serviços ONTL rodoviários, ferroviários, hidroviários, portuários, eclusas e concessões
- **Descrição/evidência:** camadas incluem espelhos, compilações e derivados de DNIT, ANTT e ANTAQ; a origem não está identificada de forma uniforme.
- **Estado / prioridade:** em investigação / alta.
- **Próxima ação:** obter metadados de cada serviço e identificar produtor original, publicador, transformações e fontes componentes.
- **Critério de encerramento:** proveniência registrada por camada e cópias da mesma base não contabilizadas como fontes independentes.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### INFRA-ENDPOINT-001 — endpoint e ID de concessões

- **Fonte/camada:** Concessões Rodoviárias FeatureServer
- **Descrição/evidência:** `/FeatureServer/35` respondeu com erro de camada inexistente; `/FeatureServer/0` retornou “Concessões Rodoviárias”.
- **Estado / prioridade:** em investigação / média.
- **Próxima ação:** confirmar o ID atual por metadata oficial do serviço.
- **Critério de encerramento:** URL e ID confirmados no catálogo de serviços e identificador obsoleto registrado como tal.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### INFRA-LAYER-001 — camada rotulada como posto de pesagem

- **Fonte/camada:** `Posto_de_pesagem_veicular/FeatureServer/6`
- **Descrição/evidência:** metadata retornou “Praça de Pedágio”, 169 pontos e campo `praca_de_pedagio`.
- **Estado / prioridade:** em investigação / média.
- **Próxima ação:** confirmar título e camada oficial; manter a distinção de posto de pesagem versus pedágio.
- **Critério de encerramento:** camada renomeada/documentada conforme metadata, ou registro em quarentena se houver contradição persistente.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### INFRA-TERMS-001 — datas, cobertura e reutilização

- **Fonte/camada:** camadas ONTL utilizadas
- **Descrição/evidência:** endpoint acessível e contagens obtidas não confirmam atualização dos dados, cobertura completa, licença nem condição operacional.
- **Estado / prioridade:** aberta / média.
- **Próxima ação:** verificar metadata e termos de cada serviço, sem reutilizar a data de modificação como referência da base.
- **Critério de encerramento:** referência temporal, cobertura e condições de uso documentadas por camada.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

## ANP

### ANP-ACCESS-001 — HTTP 403 e alternativa oficial

- **Fonte/camada:** GeoServer WMS/WFS ANP
- **Descrição/evidência:** WMS/WFS receberam HTTP 403 em 03/12/2026. A consulta WFS genérica não deve ser filtrada apenas no cliente; a camada WMS dedicada `BD_ANP:Pocos_Publicos` é visual-only.
- **Estado / prioridade:** bloqueada / alta.
- **Próxima ação:** solicitar acesso/alternativa oficial; manter somente o WMS público enquanto os termos forem apropriados e não disponibilizar feições brutas.
- **Critério de encerramento:** endpoint legítimo, filtro server-side e acesso revisados oficialmente; qualquer dado vetorial deve ter escopo de titularidade confirmado antes da integração.
- **Referência:** [catálogo](../../site/data/catalog/sources.yaml), [auditoria multimodal](./multimodal-source-audit.md).

## EPE — Gasodutos de transporte (camada 55)

### EPE-GAS-ID-001 — persistência do identificador nativo

- **Fonte/camada:** `epe-gasodutos-transporte`, MapServer/55
- **Descrição/evidência:** `OBJECTID_1` é `esriFieldTypeOID` e o índice `R42_pk` está marcado como único. Na consulta limitada ao total de 129 feições, `OBJECTID_1` e `OBJECTID` foram não nulos e distintos. A documentação não informa se os valores persistem entre revisões do serviço.
- **Estado / prioridade:** parcialmente esclarecida / média.
- **Próxima ação:** obter da EPE a regra de versionamento e persistência do OID; até lá, limitar a identidade estável ao snapshot e não tratá-la como identidade permanente da infraestrutura.
- **Critério de encerramento:** estabilidade temporal confirmada pelo produtor ou identidade explicitamente versionada por snapshot.
- **Referência:** [metadados oficiais da camada](https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55?f=pjson), [auditoria EPE](./epe-transmission-pipelines.md).

### EPE-GAS-LIC-001 — licença e redistribuição

- **Fonte/camada:** serviço ArcGIS EPE, MapServer/55
- **Descrição/evidência:** `licenseInfo` está vazio/nulo nos metadados oficiais da camada e do item. `copyrightText` informa atribuição `EPE/DPG/SPG/Gás Natural`, mas não estabelece licença nem permissão para redistribuir dados derivados. A página institucional de dados abertos consultada em 04/12/2026 (`https://www.epe.gov.br/pt/acesso-a-informacao/dados-abertos`) respondeu HTTP 404; isso não comprova nem nega licença.
- **Estado / prioridade:** bloqueada / alta.
- **Próxima ação:** solicitar à EPE, como custodiante/publicadora, o termo aplicável à camada 55 e resposta explícita sobre processamento, armazenamento local e publicação de derivados.
- **Critério de encerramento:** licença ou autorização específica documentada por URL oficial e revisada para o uso pretendido.
- **Referência:** [metadados da camada](https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55?f=pjson), [metadados do item](https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/info/iteminfo?f=json), [página institucional de dados abertos consultada](https://www.epe.gov.br/pt/acesso-a-informacao/dados-abertos).

### EPE-GAS-PROV-001 — produtor original por feição

- **Fonte/camada:** `epe-gasodutos-transporte`, campo `Fontes`
- **Descrição/evidência:** a EPE publica o serviço e informa a atribuição `EPE/DPG/SPG/Gás Natural`. Os 129 registros consultados contêm 12 referências distintas em `Fontes`; elas não foram verificadas independentemente como origem de cada geometria ou atributo.
- **Estado / prioridade:** aberta / média.
- **Próxima ação:** localizar a metodologia/dicionário da EPE e confirmar o significado das referências e sua relação com cada feição.
- **Critério de encerramento:** produtor e proveniência da geometria/atributos confirmados por documentação oficial, ou lacuna mantida explicitamente.
- **Referência:** [metadados oficiais da camada](https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55?f=pjson), [auditoria EPE](./epe-transmission-pipelines.md).

### EPE-GAS-QUALITY-001 — validade estrutural e atributos ausentes

- **Fonte/camada:** `epe-gasodutos-transporte`, snapshot de 129 feições
- **Descrição/evidência:** 129 geometrias estruturais consultadas em EPSG:4674: nenhuma nula ou vazia, 157 caminhos e 273.737 pares finitos; não foi feita validação topológica. `P_Max_Op` está ausente em 48 feições e `Transporta` em 8.
- **Estado / prioridade:** parcialmente esclarecida / média.
- **Próxima ação:** confirmar semântica, referência temporal e completude com a EPE; não imputar os valores ausentes nem interpretar categorias como situação operacional.
- **Critério de encerramento:** dicionário e data de referência oficiais, com validação topológica separada se necessária ao uso.
- **Referência:** [auditoria EPE](./epe-transmission-pipelines.md).

## IPR/PUCRS — Plataforma GIS CCUS Brasil (verificada em 2026-12-13)

Evidência em [ipr-ccus-platform.md](./ipr-ccus-platform.md).

### IPR-QUERY-001 — consultas de agregados indisponíveis

- **Fonte/camada:** `Database_05_set_publico_WFL1`, contagem e estatística no `/query`
- **Descrição/evidência:** respostas em cerca de 60 s, majoritariamente HTTP 504; a leitura paginada de registros funciona.
- **Estado / prioridade:** contornada em 13/12/2026 por perfil local / baixa.
- **Próxima ação:** nenhuma obrigatória; repetir `--aggregates` se for preciso comparar com o servidor.
- **Critério de encerramento:** cumprido para unicidade de ID, extensão, nulos e distribuição por UF, calculados sobre o snapshot.

### IPR-LIC-001 — escopo dos termos de uso

- **Fonte/camada:** plataforma e camadas
- **Descrição/evidência:** reprodução autorizada para fins não comerciais com citação; redistribuição e modificação não tratadas; `licenseInfo` vazio.
- **Estado / prioridade:** encerrada por decisão do projeto em 13/12/2026 / acompanhar.
- **Decisão:** o responsável pelo projeto enquadrou o uso como pesquisa e desenvolvimento não comercial e autorizou consulta, download, armazenamento local, processamento, derivados, modelagem e visualização no portal, com citação.
- **Limite:** não é licença adicional concedida pelo IPR. Revisar e suspender novas utilizações se o IPR/PUCRS ou titulares manifestarem restrição, ou se o projeto passar a ter finalidade comercial.

### IPR-EMIS-001 — sobreposição, unidades e referência das emissões

- **Fonte/camada:** camadas 2–6, 7–12, 325, 1375 e 1377
- **Descrição/evidência:** contagens coincidentes entre "Emissões" e "Unidades Emissoras"; nomes de campo divergentes; ano-base não declarado no schema.
- **Estado / prioridade:** aberta / alta.
- **Verificado em 13/12/2026:** por nome e coordenada, as camadas 7, 9, 10, 11 e 325 repetem integralmente as unidades; há muitos valores de CO₂ iguais a zero.
- **Próxima ação:** consultar a metodologia do atlas sobre ano-base, unidade, método e significado dos zeros.
- **Critério de encerramento:** regra de não duplicação, unidade, ano-base e método documentados.

### IPR-VERSION-001 — dois serviços públicos

- **Fonte/camada:** `Database_05_set_publico_WFL1` e `Database_08_agosto_publico_WFL1`
- **Descrição/evidência:** só o primeiro é referenciado pela Web Experience oficial; o segundo tem camadas adicionais.
- **Estado / prioridade:** aberta / média.
- **Próxima ação:** confirmar com o IPR a versão vigente.
- **Critério de encerramento:** versão de referência confirmada pelo publicador.

## Portais adicionados em 2026-12-13

### GEO-ACCESS-002 — IBGE e SEEG recusam requisição simples

- **Fonte/camada:** `ibge-geociencias`, `seeg-emissoes`
- **Descrição/evidência:** HTTP 403 em 13/12/2026.
- **Estado / prioridade:** aberta / média.
- **Próxima ação:** acessar manualmente pelo navegador ou obter endpoint oficial de dados; não contornar o bloqueio.
- **Critério de encerramento:** caminho legítimo de acesso documentado.

## Pendências transversais

### GEO-QUALITY-001 — validação integral de camadas

- **Fonte/camada:** camadas com amostras limitadas
- **Descrição/evidência:** consultas reproduzidas e amostras não substituem validação integral de geometria, atributos, completude ou IDs.
- **Estado / prioridade:** aberta / alta.
- **Próxima ação:** definir escopo e teste de qualidade por camada antes de qualquer harmonização.
- **Critério de encerramento:** relatório reprodutível por camada, com limites e contagens, ou restrição de uso explicitamente aceita.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

### GEO-META-001 — datas de referência e atualização

- **Fonte/camada:** fontes e datasets do catálogo
- **Descrição/evidência:** data de consulta, publicação e modificação do portal não equivalem necessariamente à data dos dados.
- **Estado / prioridade:** aberta / média.
- **Próxima ação:** confirmar data de referência e frequência em documentação do produtor.
- **Critério de encerramento:** cada data classificada por seu significado e fonte, ou indicada como não verificada.
- **Referência:** [source-register.md](./source-register.md).

### GEO-LICENSE-001 — licenças individuais

- **Fonte/camada:** datasets e serviços do catálogo
- **Descrição/evidência:** termos gerais do portal não comprovam a licença específica de cada arquivo/camada.
- **Estado / prioridade:** aberta / alta.
- **Próxima ação:** verificar termos por dataset antes de redistribuir, transformar ou publicar feições.
- **Critério de encerramento:** licença e permissões registradas com URL oficial e escopo; sem confirmação, manter como não confirmada e não publicar dados derivados.
- **Referência:** [padrão do catálogo](./catalog-standard.md).

### GEO-ID-001 — identificadores nativos

- **Fonte/camada:** camadas sem chave comprovadamente estável
- **Descrição/evidência:** IDs nulos, duplicados, constantes ou com estabilidade não confirmada não devem originar identidade estável.
- **Estado / prioridade:** aberta / alta.
- **Próxima ação:** auditar unicidade/nulos por camada e verificar semântica no dicionário.
- **Critério de encerramento:** chave nativa documentada e testada; caso contrário, manter identidade provisória ou não resolvida.
- **Referência:** [modelo canônico de ativos](./geospatial-asset-model.md).

### GEO-OPS-001 — operação e disponibilidade

- **Fonte/camada:** infraestrutura mapeada
- **Descrição/evidência:** geometria e atributos públicos não demonstram operação atual, acesso, capacidade ou restrição.
- **Estado / prioridade:** aberta / média.
- **Próxima ação:** localizar fontes operacionais oficiais e registrar validade temporal por ativo/camada.
- **Critério de encerramento:** evidência operacional apropriada ao uso ou estado `not_assessed` preservado.
- **Referência:** [matriz de lacunas](./attribute-gap-matrix.md).

### GEO-CO2-001 — compatibilidade com CO₂

- **Fonte/camada:** futuras avaliações de infraestrutura
- **Descrição/evidência:** nenhuma fonte auditada estabelece, por si só, compatibilidade técnica para transporte de CO₂ com contaminantes.
- **Estado / prioridade:** aberta / baixa.
- **Próxima ação:** definir metodologia, escopo de engenharia e evidências antes de qualquer classificação.
- **Critério de encerramento:** método e estudos específicos aprovados, com limitações e rastreabilidade; não inferir compatibilidade por atributos públicos.
- **Referência:** [modelo canônico de ativos](./geospatial-asset-model.md).

## Lote 8A — piloto Espírito Santo (2026-12-13)

Evidência em [pilot-es-network.md](../research/pilot-es-network.md). Todas abertas.

### IPR-TOPO-001 — nomes de extremidades e derivações

- **Camada:** 367 e 366.
- **Descrição:** Cacimbas e Lagoa Parda/Suruaca aparecem com grafias diferentes; o Ramal Anchieta declara origem em um km do GASCAV sem nó correspondente.
- **Próxima ação:** confirmar com TAG, ANP ou operador; lista em `data/networks/pilot_es/candidate_links.csv`.
- **Critério de encerramento:** cada par confirmado ou rejeitado por documento.

### IPR-TOPO-002 — geometria contradiz destino declarado

- **Camada:** 367, Fazenda Cedro (13,0 km, feições 309 e 317) e Lagoa Suruaca (2,7 km).
- **Próxima ação:** verificar se há derivação em outra linha; não mover nem unir vértices.

### IPR-TOPO-003 — feições repetidas ou segmentadas

- **Camada:** 367 e 366; 562/565 e 564/569 têm geometria idêntica.
- **Próxima ação:** obter a definição de segmento da fonte antes de somar comprimentos ou capacidades.

### IPR-TEXT-001 — texto e unidades inconsistentes

- **Descrição:** caracteres substituídos em nomes, "Fazanda Cedro", `Cap_m3d` com formatos mistos, Porto Central com `UF = RJ` dentro do ES. Valores preservados.

### IPR-EMIS-002 — emissores do Espírito Santo

- **Descrição:** possível sobreposição entre camadas 4 e 5 (Lasa, Alcon); Suzano com `CO2_kt` zero; ArcelorMittal com 5,3 kt calculados.
- **Próxima ação:** verificar em inventário oficial antes de usar volumes em cenário.

## Lote 8B — piloto Espírito Santo (2026-12-13)

Evidências em `data/networks/pilot_es/`. Atualização das pendências do 8A:

- IPR-TOPO-001: parcialmente resolvida (Cacimbas, Lagoa Suruaca e quatro
  derivações); seguem abertas Lagoa Parda, SDV-02 e Anchieta/GASCAV.
- IPR-TOPO-002: classificada como `CONTRADICTED` para o término físico; a
  geometria oficial do duto continua não obtida.
- IPR-EMIS-002: classificada em `emissions_issues.csv`; valores corretos e
  ano-base seguem abertos.

### ANP-OPER-001 — existência declarada x operação

Planos de desenvolvimento indicam óleo por caminhão e gás queimado ou ventilado
em campos cujos dutos constam como existentes. Confirmar a situação atual antes
de qualquer reaproveitamento.

### FUNAI-ACCESS-001 — WFS recusa feições

HTTP 403 em 2026-12-13. Solicitar acesso ou usar a publicação do IBGE com a
limitação de data (2022).

### RESTR-GAP-001 — camadas não avaliadas

Vegetação nativa (MapBiomas), APP, zonas de amortecimento, cavernas,
assentamentos, processos minerários, fundiário, geotecnia e ambiente marinho.

### RESTR-LIC-001 — licenças

IBGE e Terrain Tiles: termos não verificados em detalhe. CNUC: CC-BY.

## Lote 8C — restrições do piloto (2026-12-13)

- RESTR-GAP-001: parcialmente resolvida (uso do solo do IJSN, APP do CAR, zonas
  de amortecimento estaduais, cavernas, assentamentos, mineração). Seguem
  abertas: MapBiomas (403), geotecnia regional, fundiário, amortecimento federal
  e municipal, ambiente marinho.
- RESTR-LIC-001: inclui agora as camadas do GeoBases-ES (página de termos 404).

### LEG-DIST-001 — distâncias de dutos a terras indígenas e quilombos

O Anexo da Lei 15.190/2025 fixa 5 km fora do bioma Amazônia; há ações no STF.
**Critério de encerramento:** decisão do STF ou revisão jurídica da aplicação à
triagem.

## Lote 8D — auditoria dos critérios (2026-12-13)

- LEG-DIST-001: aberta. Os 5 km deixam de classificar corredores sem modal. ADI
  7913 não verificada (STF respondeu 403).
- LEG-NORM-001: conferir em fonte oficial a vigência do Decreto 99.556/1990,
  10.935/2022 (ADPF 935), CONAMA 347/2004 e CONAMA 428/2010.
- LEG-RTDT-001: obter a Resolução ANP 6/2011 consolidada; ISO 27913:2024 e
  DNV-RP-F104 não consultadas.
- DATA-DUTO-001: traçados repetidos na camada de gasodutos IPR e “Ramal Anamã”
  com geometria no ES.
- SENS-001: o histórico do Git ainda contém posições de sítios e cavernas (o
  portal deixa de servi-las com a 8D). **Critério de encerramento:** decisão do
  responsável sobre o histórico.
