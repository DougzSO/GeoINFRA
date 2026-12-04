# Pendências de investigação de fontes geoespaciais

Registro operacional central das questões abertas. Uma estrutura de dados, uma
resposta HTTP ou uma amostra não encerra uma pendência sem a evidência indicada.
Datas abaixo referem-se à última verificação, em 2026-12-04.

Evidências detalhadas do Lote 4 estão em
[multimodal-source-audit.md](./multimodal-source-audit.md). O relatório local
por feição ANTAQ fica em `data/interim/lote4/antaq-audit-report.json` e não é
versionado enquanto a licença específica não for confirmada. Os dados brutos
originais devem permanecer intactos.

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
- **Descrição/evidência:** o portal declara CC BY-ND 3.0 para conteúdo do site; não foi localizada licença específica ou arquivo de licença no ZIP.
- **Estado / prioridade:** bloqueada / alta.
- **Próxima ação:** obter termos específicos do arquivo junto à ANTAQ antes de redistribuir, transformar ou publicar feições.
- **Critério de encerramento:** licença/termo específico arquivado e sua permissão para uso pretendido revisada.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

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
- **Descrição/evidência:** termos gerais do portal não confirmam a licença específica do arquivo; não há licença no ZIP.
- **Estado / prioridade:** bloqueada / alta.
- **Próxima ação:** obter confirmação da ANTAQ sobre reutilização e redistribuição.
- **Critério de encerramento:** termo específico documentado e compatível com o uso pretendido.
- **Referência:** [auditoria multimodal](./multimodal-source-audit.md).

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
