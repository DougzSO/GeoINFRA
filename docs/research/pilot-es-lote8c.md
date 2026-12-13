# Lote 8C — restrições, classificação dos corredores e aba Modelar (ES)

Data: 2026-12-13. Revê o [Lote 8B](pilot-es-lote8b.md). Método:
[ADR-0007](../decisions/ADR-0007-restriction-groups-and-modelar.md). Dados do
IPR/PUCRS: PUCRS. Instituto do Petróleo e dos Recursos Naturais. Plataforma GIS
CCUS Brasil. Porto Alegre: IPR, 2024.

**Todos os traçados são `HYPOTHETICAL`.** Não estão construídos, autorizados ou
em operação, não têm custo e nenhum foi demonstrado como viável.

## 1. Fontes incorporadas e lacunas

Inventário com instituição, serviço, data, licença, limitações e hashes:
[layers_inventory.csv](../../data/networks/pilot_es_hypothetical/layers_inventory.csv).
Documentos legais:
[documents_manifest.csv](../../data/networks/pilot_es_hypothetical/documents_manifest.csv).

Novas em relação ao 8B: uso do solo IJSN 2019–2020; UC e zonas de amortecimento
estaduais (IEMA); assentamentos (INCRA); sítios arqueológicos (IPHAN); cavernas
(ICMBio/CECAV); quilombos (INCRA); processos minerários (ANM); relevo e setores
de risco (SGB/CPRM); drenagem com ordem de Strahler (ANA); APP do CAR.

Lacunas: FUNAI e MapBiomas (HTTP 403, não contornado), acesso direto à ANM,
geotecnia e suscetibilidade regional, fundiário, faixas de servidão, zonas de
amortecimento federais e municipais, área marítima. Licenças das camadas do
GeoBases-ES não verificadas.

## 2. Resultados

36 alternativas (3 origens, 2 destinos, 6 cenários). Extensão em km:

| Origem → destino | S_dist | S_base | S_amb | S_coloc | S_afast | S_perm |
|---|---:|---:|---:|---:|---:|---:|
| Tubarão → Lagoa Parda | 88 | 115 | 115 | 112 | 129 | 115 |
| Tubarão → UTGC | 107 | 138 | 156 | 134 | 143 | 138 |
| Aracruz → Lagoa Parda | 38 | 47 | 47 | 45 | 54 | 47 |
| Aracruz → UTGC | 57 | 82 | 94 | 67 | 78 | 82 |
| Cachoeiro → Lagoa Parda | 191 | 253 | 261 | 256 | 266 | 253 |
| Cachoeiro → UTGC | 210 | 276 | 302 | 278 | 281 | 276 |

Classificação: **36 `RESTRICTED`**; nenhuma `SCREENING_PASS`, `REJECTED` ou
`INSUFFICIENT_DATA`. Os 24 traçados originais do 8B, reavaliados, também são
`RESTRICTED`
([original_evaluation.csv](../../data/networks/pilot_es_hypothetical/original_evaluation.csv)).

Motivos:

- 32 passam a 5 km ou menos de terra indígena ou quilombo. Para Aracruz é
  inevitável, pois a unidade fica a 2,3 km de uma terra indígena. Para Tubarão e
  Cachoeiro, `S_afast` sai do entorno.
- 30 cruzam concessão de lavra ou licenciamento mineral, inclusive os `S_afast`
  de Tubarão e Cachoeiro.

### Alterações em relação ao 8B

`S_dist` praticamente não muda (até 0,2%). Nos demais cenários com original
correspondente, a variação vai de −1,5% a +26% (Aracruz → UTGC), e parte dos
traçados `S_base` muda de posição. O detalhe por alternativa está em
[corridors.csv](../../data/networks/pilot_es_hypothetical/corridors.csv).

`S_perm` coincide com `S_base`: liberar o grupo B com penalidade alta não altera
o caminho.

### Sensibilidade à resolução

Com células de 500 m, a extensão varia de −11% a +43% em relação a 250 m. A
classificação não muda. Extensões individuais não devem ser lidas como precisas.

## 3. Inspeção visual e geométrica

Feita na aba Modelar (navegador sem interface) e por verificação das linhas.

- Sem autointerseções nem trechos fora do estado; extremidades a menos de 170 m
  dos ativos.
- `S_dist` gera retas longas (até 47 km), efeito do custo uniforme; não são
  traçados plausíveis e servem só como referência de distância.
- Vários traçados contornam limites de terras indígenas na menor distância que a
  grade permite.
- Há compartilhamento de trechos entre origens no eixo Vitória–Linhares e
  travessia do rio Doce nos acessos à UTGC.
- As travessias são contagens na grade, não um projeto de cruzamento.

## 4. Portal

Nova aba **Modelar** → Estudos espaciais preliminares → Piloto Espírito Santo →
Corredores hipotéticos: mapa, camadas, tabela, filtros e ficha por alternativa.
Explorar não foi alterado e não mostra os corredores. Não há controles
técnico-econômicos.

## 5. Reprodução

```powershell
.\.venv\Scripts\python.exe scripts\build_hypothetical_corridors.py
.\.venv\Scripts\python.exe scripts\fetch_app_along_corridors.py   # consulta o WFS
.\.venv\Scripts\python.exe scripts\export_modelar_data.py
```

O primeiro e o terceiro leem arquivos locais em `data/raw/`, que não são
versionados e não têm download automatizado.

## 6. Próximo passo

Lote 9: parâmetros com fonte rastreável e implementação do TTEA. Antes disso,
revisar pesos e grupos com especialista e obter camadas marinhas para destinos
no mar.
