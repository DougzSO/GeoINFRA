# ADR-0036 — ES na visão dinâmica: configurações a–e, rotulado como hipótese

Data: 16/12/2026. Situação: **ACCEPTED** (autorizado pelo responsável em 16/12/2026; a
verificação visual do mapa em navegador é do responsável). Supera o
[ADR-0030](ADR-0030-es-no-portal-como-demonstracao.md) **apenas** quanto a "só a configuração a"
e à visão `corridors` como padrão. O aviso fixo de demonstração do ADR-0030 continua.

Aceito pelo responsável em 27/12/2026; a conferência visual será feita ao final.

## Decisão

1. `portal_engine.allowed_configs: [a, b, c, d, e]` no ES. O ES abre na visão `dynamic`, com o
   aviso fixo (`[data-dyn=notice]`); a visão `corridors` do 8E continua como segunda aba
   (`view_tabs`), com o estado salvo por `"<piloto>:<visão>"`.
2. Oferta: só o que já existe (IPR e 10B-1). Apenas O3 tem valor (394 kt, central), com origem
   **HIPÓTESE**. O1, O2 e C1 não têm valor: ficam excluídos e visíveis, sem zero inventado.
3. Faixa de referência da config c: as 46 linhas de gás (`service == gas`) do 8A (camada IPR
   367, por FID), `ES-GAS-8A`. É **faixa geográfica de referência, sem presunção de reuso nem de
   conectividade entre ativos**. Células da linha bloqueadas no cenário `S_ref` ficam
   transitáveis com multiplicador 1; o número delas consta em `policy()`. Células fora do
   continente são descartadas.
4. Destino único: só D2 (UTGC Cacimbas, camada 33, FID 3) é destino do tronco
   (`network.destination: D2`) e do caminhão (`modes.road`, nota HIPÓTESE). D1 ("campo de menor
   resistência") termina em células diferentes por cenário e fica sem destino rodoviário único
   (`destinations_without_single_cell` na matriz).
5. Rodovias: IBGE BC250 (`CCAR:BC250_2023_Trecho_Rodoviario_L`), só a camada de rodovias,
   baixada por `scripts/fetch_pilot_road_layer.py` e rasterizada por
   `scripts/build_road_raster.py` na grade 250 m (EPSG:31984), janela de 920 colunas (continente;
   sem ilhas). 71.641 células de estrada.
6. Roteamento em células: `scripts/corridor_surface_resistance.py` (adaptador pelo método, não
   pelo piloto) reconstrói a superfície de `S_ref` e regera as 66 rotas; a diferença de
   comprimento contra `corridors.csv` foi 0,0 km. O custo km-equivalente por passo **não** é
   reportado (11 cenários, 11 superfícies): `km_eq` nulo, peso `km`.
7. `criteria_presets` fica `[]`: há uma fonte só e `build_criteria_table.py` é específico do SP.
8. Camadas de contexto do ES (emissores, campos, dutos, portos, terminais) geradas por
   `scripts/build_context_layers.py` a partir de `portal.context_build`.

## O que isto não é

Não é rota, custo de ativo real, viabilidade nem validação de engenharia. Dutos de escoamento
de gás não são rotulados como prontos para CO₂. O LP do ES continua `[BLOCKED]`.
