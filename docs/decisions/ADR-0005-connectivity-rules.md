# ADR-0005: regras de conectividade da rede do piloto

- **Data:** 13/12/2026
- **Estado:** adotada no Lote 8A; revisável quando houver evidência melhor

## Contexto

A camada de dutos da Plataforma GIS CCUS Brasil declara `Origem` e `Destino`
para parte das feições. Não há identificador de nó, e a mesma instalação
aparece com grafias diferentes. Rodovias e ferrovias não declaram extremidades.

## Decisão

1. Só há aresta quando a feição declara `Origem` **e** `Destino`.
2. Duas arestas compartilham um nó quando declaram o mesmo nome (ignorando
   acentos, caixa e espaços), na mesma camada, e o tipo identifica uma única
   instalação: estação, unidade de tratamento, plataforma ou satélite.
3. "Campo de produção" (área) e códigos genéricos (PLEM, PLET, válvula,
   ponto de entrega) recebem um nó por aresta.
4. Grafias diferentes não são unificadas; ficam em `candidate_links.csv` como
   `unconfirmed`.
5. Geometria nunca cria nem une nós. Apenas aponta contradição quando
   extremidades de arestas que compartilham um nó distam mais de 1 km (limite
   de triagem, sem significado de engenharia).
6. Feições com mesmo nome, classe, origem e destino formam uma aresta sem
   comprimento, porque podem ser segmentos ou duplicatas.
7. Gás e óleo são redes separadas. O sentido é o declarado; reversão não foi
   avaliada.
8. `existing_declared` e `indicative` só quando a fonte declara; caso
   contrário, `not_declared`.

## Consequências

A rede é deliberadamente fragmentada. Ela não demonstra operação atual,
capacidade disponível nem compatibilidade com CO₂. Confirmar um candidato exige
documento do operador ou de órgão oficial, registrado junto da mudança.
