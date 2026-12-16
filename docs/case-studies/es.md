# Estudo de caso: Espírito Santo (demonstração hipotética)

Demonstração do motor sobre corredores hipotéticos. Não é rota, custo de ativo real nem viabilidade.
Todos os números deste documento vêm de [`docs/results/es.md`](../results/es.md) e
[`es.csv`](../results/es.csv), gerados por `scripts/build_results_summary.py`; um teste confere.

## Pergunta

Os corredores hipotéticos de resistência do Espírito Santo, calculados no lote 8E, podem servir de grafo
para o mesmo motor de alternativas que o caso de São Paulo? O piloto existe para provar que o método é
reutilizável em outra região, sem alterar dados.

## Área, fontes e destino

- **Área:** Espírito Santo terrestre, em grade de 250 m.
- **Fontes:** o contrato lista 3 nós de oferta (O1, O2 e O3). Só O3 tem oferta hipotética: 394,0 kt no
  cenário central (229,6 a 558,5). O1 e O2 ficam excluídos, "sem oferta registrada", e não são tratados como zero.
- **Destinos:** D1 (campo terrestre candidato de menor resistência) e D2 (porta de entrada hipotética em
  UTGC Cacimbas). Nenhum tem capacidade registrada.

## Dados usados

Camadas de restrição do ES (IEMA, IPHAN, ICMBio/CECAV, ANM, INCRA, SGB, ANA, IJSN; via GeoBases-ES ou
serviços oficiais), CAR, relevo SRTM e a plataforma GIS CCUS Brasil (PUCRS). O grafo do preset
corridors-8E tem 1.623 nós e 1.941 arestas. As licenças de várias camadas não foram verificadas.

## Configurações rodadas

Só a configuração **a** (rotas independentes: uma rota por fonte) roda no ES (ADR-0030). A rede
compartilhada e a faixa de referência não se aplicam: não há duto de referência no contrato nem superfície de
custo para o construtor de rede (ADR-0034). Os corredores seguem o índice de resistência do lote 8E.

## Principais resultados

| Alternativa | Entregue (kt) | Ramal (km) | Custo anual (USD) | LCOT (USD/t) |
|---|---|---|---|---|
| a, rotas independentes | 394,0 | 191,0 | 16,5 milhões | 41,91 |

- O custo de 16,5 milhões se divide em 14,2 milhões de CAPEX anualizado e 2,4 milhões de OPEX (derivados
  dos parâmetros PIPE-CRF 0,1500 e PIPE-OM 0,0250).
- Há uma só fonte atendida; a "dispersão entre fontes" é trivial.
- Figuras: [LCOT](../results/figures/es-lcot.svg), [trechos](../results/figures/es-mapa.svg).

## Limitações

- **O período da oferta não é declarado** nas camadas de origem (kt por período não declarado). O motor
  anualiza o custo e rotula a oferta como por ano; por isso o LCOT não tem interpretação temporal: ele mostra
  que o motor funciona, não o custo de um projeto.
- Oferta hipotética em um só nó (O3); nenhuma é emissão observada.
- Corredores de índice de resistência, com pesos não calibrados; nenhum par de corredores atingiu o
  indicador de estabilidade do lote 8E.
- Custo de literatura convertido por índices dos EUA; itens como compressão e terminais não entram.
- Modal não definido. Só o duto é analisado; rodoviário, ferroviário e hidroviário não têm terminais no contrato.

## Caminhão com e sem liquefação

As alternativas d e e do ES, com a liquefação do caminhão ligada e desligada (ADR-0038), estão nos
[resultados do ES](../results/es.md). Valem os mesmos limites de demonstração hipotética.

## Próximos passos

1. Declarar o período da oferta junto à fonte, ou manter o piloto só como demonstração.
2. Registrar capacidade de recebimento dos destinos, hoje ausente.
3. Só então avaliar redes compartilhadas e a faixa de referência para o ES.
4. Refazer os resultados depois de cada mudança: `python scripts/build_results_summary.py`.
