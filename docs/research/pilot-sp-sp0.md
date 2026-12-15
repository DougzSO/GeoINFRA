# Piloto SP — SP-0: inventário e primeira base espacial

> **Correção (SP-1c, 14/12/2026):** os 21.318 kt/ano de fermentação abaixo somam
> capacidade de etanol anidro e hidratado e não são uma estimativa válida. O
> portal deixou de exibi-los. Ver [pilot-sp-sp1c](pilot-sp-sp1c.md). O texto
> abaixo é o registro histórico.

**Data:** 14/12/2026. **Situação:** estudo preliminar para revisão visual
(conjunto `sp-0.3`, que corrige os nomes
das unidades de conservação do `sp-0.2`). Nenhum traçado, rede, custo ou capacidade foi produzido.

**Pergunta:** como transportar o CO₂ de usinas do interior de São Paulo até a
REPLAN por uma rede de coleta e carbodutos hipotéticos, usando OSBRA e GASBOL
como referências geográficas e comparando configurações.

## Reprodução

`python scripts/build_sp0.py` (só leitura de snapshots locais). Saídas em
`data/networks/pilot_sp/` (com `manifest.json` e SHA-256) e em
`site/static/data/modelar/pilot-sp-0/`. CRS de origem: EPSG:4674; distâncias e
comprimentos geodésicos no GRS80, em km.

## Fontes

Registro em `data/networks/pilot_sp/sources.csv`.

## Unidades de biocombustíveis

161 unidades dentro do polígono de SP (152 de etanol, 5 de biodiesel, 3 de
biometano, 1 outra); 152 com emissão informada.

| Componente publicado pelo IPR | kt CO₂/ano | Natureza |
|---|---|---|
| Fermentação | 21.318 | fluxo de processo, em geral concentrado |
| Cogeração | 7.819 | combustão (biomassa), diluído |
| Total publicado | 29.163 | difere da soma em 3 registros |

Nenhum valor é CO₂ capturado, capturável ou ofertado. Faltam ano-base, método,
fator e hipótese de safra; fração de captura, pureza, disponibilidade sazonal e
município não constam. 16 registros têm ressalvas (coluna `quality_flags`).
O identificador é o `FID` da camada, sem estabilidade garantida.

Os limiares de porte e de distância são **parâmetros de seleção** ajustáveis na
aba Modelar, desligados por padrão. Nenhuma unidade foi excluída.

## REPLAN

Ponto da camada IPR de emissões de refino (Paulínia; lat −22,72946, lon
−47,14792). A 1,9 km do traçado mapeado do OSBRA e a 1,5 km do GASBOL. A
emissão atribuída à refinaria não faz parte deste estudo. O ponto não comprova
instalação de recebimento, condicionamento, compressão ou injeção de CO₂.

## OSBRA e GASBOL

| | OSBRA | GASBOL (tronco) |
|---|---|---|
| Existente | oleoduto Paulínia–Brasília | gasoduto Bolívia–Brasil |
| Camada IPR | 366, trechos 13 e 14 | 367, trechos 540 e 547 |
| Dentro de SP | 333,6 km, até a divisa com **MG** | 545,9 km, da divisa com MS a Paulínia |
| Continuidade no recorte | 1 componente | 1 componente |
| Diâmetro publicado | 20 e 12 pol | 32 pol |

Outros ramos do GASBOL em SP (Guararema e sul) são desenhados como contexto e
não entram nas distâncias. Os atributos de extensão publicados são do duto ou
trecho inteiro, não do recorte. A geometria é cartográfica, de precisão e data
não informadas. Não há faixa de domínio comprovada, e não se presume
reutilização, conversão ou disponibilidade para CO₂.

Pontas do recorte (lon, lat): OSBRA de (−47,1312; −22,7223) em Paulínia a
(−47,8607; −20,0493) na divisa com MG; GASBOL de (−47,1332; −22,7200) em
Paulínia a (−51,7169; −20,9740) na divisa com MS. Os comprimentos são medidos
pelo GeoINFRA na geometria local; a extensão publicada na fonte fica em campo
separado (`published_extent_km`).

## O que o mapa mostra

- usinas e outras unidades, com rótulo nas maiores emissoras da seleção (25 por
  padrão: escolha de exibição, não critério);
- **ligações esquemáticas**: reta tracejada de cada unidade destacada ao ponto
  mais próximo do OSBRA ou do GASBOL. Não são ramais projetados, rotas nem
  conexão, e suas extensões não são somadas;
- anéis de 100, 200 e 300 km em torno da REPLAN, com a soma da emissão bruta da
  seleção dentro de cada um;
- refinarias (IPR 11) e terminais (IPR 37) como contexto.

## Camadas territoriais

Incluídas: limite de SP (IPR 21) e 295 unidades de conservação do CNUC 2025-08
que tocam o estado (simplificadas, só para exibição). A consulta APP/CAR feita no
ES **não** cobre SP.

Lacunas: terras indígenas e quilombolas (os arquivos locais são do ES; as camadas
IPR 281 e 287 vieram sem geometria), APP/CAR, cavernas, sítios, hidrografia e
travessias, relevo, uso do solo, áreas urbanas, mineração, assentamentos,
etanolduto e terminais de etanol, rodovias e ferrovias.

## Aplicabilidade da Matriz 0.2

Nenhum peso do ES é transferido. Classificação preliminar, sem novos valores:

| Situação | Itens |
|---|---|
| Conceito comum; peso a rejustificar | UCs, RPPN, terra indígena, quilombola, assentamento, massa d'água, travessias, declividade, áreas urbanas, sítios, cavernas, mineração |
| Exige fonte ou classe de SP | mata nativa e inicial, brejo, afloramento, planície, escarpa, setor de risco, zona de amortecimento estadual, uso desconhecido, APP |
| Provavelmente sem ocorrência no interior | mangue, restinga (confirmar com as camadas) |
| Novo ou a avaliar | uso agrícola (cana), servidões e acessos rurais, faixa de etanolduto |
| Gatilho de consulta, não exclusão | Lei 15.190/2025 e Portaria 60/2015, conforme modal e licenciamento |
| Não transferir | pesos de `S_ref` e demais cenários; `S_perm` |

A co-localização com dutos é central aqui e por isso precisa ser testada contra a
alternativa sem referência (D), para não presumir a vantagem que se quer medir.

## Alternativas a preparar (desenho, sem cálculo)

| Id | Tronco | Ramais | Depende de |
|---|---|---|---|
| A | segmentos relevantes junto ao OSBRA | hipotéticos, das unidades selecionadas | grade de custo espacial de SP |
| B | idem, GASBOL | idem | idem |
| C | combinação de A e B | idem | topologia sustentar a junção |
| D | nenhum imposto | rede por menor resistência até a REPLAN | camadas territoriais completas |

Regras comuns: trechos compartilhados contam uma vez na extensão; a mesma
seleção de unidades e as mesmas camadas valem para todas; comparar extensão,
travessias, condicionantes e cobertura de oferta. Sem vazão, diâmetro, pressão,
eficiência de captura ou custo até haver base. Proximidade geométrica não cria
conexão.

## Pendências e documentos necessários

| Lacuna | O que resolve |
|---|---|
| Ano-base e método das emissões | nota metodológica do IPR/CCUS Brasil |
| Produção por unidade e safra | dados ANP ou UNICA por planta, com ano |
| Fração capturável e perfil sazonal | estudo de captura em destilarias com fonte |
| Município | malha municipal do IBGE (download a autorizar) |
| Camadas territoriais de SP | FUNAI, INCRA, IPHAN, CECAV, ANA, MapBiomas, DataGEO-SP (download a avaliar) |
| Faixas e traçados | cadastro oficial Transpetro/TBG ou EPE, com permissão de uso |
