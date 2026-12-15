# ADR-0019 — SP-2.5: registro de parâmetros faltantes e etapas posteriores

Data: 15/12/2026. Situação: aceito para o escopo exploratório do SP-2. Não aprova rota,
capacidade, custo nem viabilidade.

## Contexto

O SP-2.4 mostrou que, em árvore, o LP não escolhe rota: reproduz a vazão exigida. Para ir
além, faltam parâmetros que o estudo não tem. Registrá-los de forma estruturada evita
inventar valores e mostra o que bloqueia cada etapa.

## Decisão

1. Manter `data/supply/sp2/missing_parameters.csv` como registro único dos parâmetros
   faltantes, com id, descrição, unidade, valor atual, status (conhecido, estimado,
   hipotético, ausente, pendente), classe de evidência e fonte, data, geografia,
   incerteza, efeito na modelagem, etapa dependente, prioridade, entidade responsável e
   se bloqueia ou apenas refina. Parâmetro ausente não tem valor; CAPEX e OPEX ficam
   vazios até haver fonte com ano-base, tecnologia e geografia.
2. O objetivo futuro **não é necessariamente uma rota única**. É gerar e comparar rotas
   alternativas sob parâmetros e cenários diferentes (o caso-base incluído), com troncos
   e ramais compartilhados, e, depois, nós de transferência multimodais com custo,
   tempo, infraestrutura e restrições próprios, não só conexão geométrica.
3. Cinco etapas separadas: (1) rede fixa e vazão exigida (feita, SP-2); (2) geração e
   comparação de rotas alternativas; (3) otimização de fluxo e capacidade;
   (4) expansão multimodal; (5) avaliação tecno-econômica e cenários de investimento.
4. Nenhuma rede multimodal fictícia é implementada. O motor GeoINFRA continua comum e
   cada piloto mantém sua configuração.

## Consequências

- A etapa 2 depende sobretudo de condição fundiária e ambiental dos corredores e das
  coordenadas dos 11 produtores; a 3, de capacidade de recebimento, especificação do CO₂
  e dados de duto; a 4, de terminais e custos de transferência; a 5, de CAPEX, OPEX e
  taxa de desconto.
- O registro é atualizado quando uma fonte rastreável preencher um parâmetro; o teste
  `tests/test_sp2_missing_parameters.py` recusa valor em parâmetro ausente.
