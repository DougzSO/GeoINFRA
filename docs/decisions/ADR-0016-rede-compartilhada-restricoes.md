# ADR-0016 — Rede compartilhada, fim do paralelismo e política de restrições

Data: 14/12/2026. Situação: aceito para experimentos. Não aprova pesos,
corredor nem rota.

## 1. Paralelismo com OSBRA e GASBOL retirado

Não há evidência de disponibilidade, direito de passagem, compatibilidade ou
reaproveitamento. O custo não tem mais fator de proximidade; OSBRA e GASBOL são
referências geográficas. A primeira rodada
([relatório](../research/pilot-sp-sp1b-experiments.md)) fica preservada como
experimento com **fator de paralelismo não validado**. As alternativas A, B e C
dependiam desse fator ou de um tronco imposto e não são mais geradas.

## 2. Rede compartilhada

Várias fontes e um destino, cada trecho contado uma vez. Sem capacidade nem
vazão, ativar trechos a custo fixo equivale à árvore de Steiner mínima. Usa-se a
heurística de Takahashi–Matsuyama, árvore geradora mínima das células escolhidas
e poda (`src/geoinfra/network_design.py`). **Não é exata**: para custos não
negativos e simétricos, custa no máximo `2(1 − 1/t)` vezes o ótimo. A união de
caminhos independentes fica como referência comparativa.

## 3. Restrições: bloqueio, penalidade e alerta

- **Bloqueio:** só com fundamento normativo aplicável, situação territorial
  identificada e geometria confiável para excluir. Nenhum critério de SP ou ES
  reúne hoje os três.
- **Penalidade:** impacto representável por variável justificável (construção em
  área urbana, água, declividade, travessias). Não substitui análise jurídica.
- **Alerta:** situação legal não resolvida, geometria incompleta, fonte
  declaratória, proxy ou falta de dado. Ausência de dado não é ausência de
  restrição.

Classificação por linha: `restriction-classes.csv` em
[SP](../../data/assumptions/pilot-sp/restriction-classes.csv) e
[ES](../../data/assumptions/pilot-es/restriction-classes.csv). Nenhum peso ou
estado aplicado mudou: os corredores 8E do ES seguem com os bloqueios de triagem
e a coluna `differs_from_matrix` mostra a divergência.

Na referência nova (**P**), a APA passa a alerta e sai do custo; **W1**, que a
precifica, é mantida para comparação.

## 4. Drenagem

As fontes não são fundidas. A BHO 2017 50K contém só cursos com área de
contribuição de 50 km² ou mais, deriva de base em 1:1.000.000 e é marcada pela
ANA como desatualizada. Para **detectar travessias**, o IBGE BC250 é a fonte
principal; a ANA fica como variante de sensibilidade e única fonte de
hierarquia. A escolha não vale para outros usos.

**Atualização (14/12/2026):** a rede de drenagem da CPLA 2013 entrou como
terceira variante, sem fusão. Os totais da rede mudam pouco e a geometria muda;
não há evidência de que uma camada seja mais precisa. As três ficam como
sensibilidade, e o IBGE segue como referência de trabalho por continuidade
([fechamento](../research/pilot-sp-sp1b-closure.md)).

## 5. Estados dos dados

Adquirido, íntegro (contagens e SHA-256), validado, utilizável internamente e
liberado para redistribuição são estados distintos. Nenhuma camada adquirida em
14/12/2026 tem conteúdo validado nem foi liberada para redistribuição. O CANIE
segue restrito até o CECAV esclarecer a divergência entre a página, que permite
reuso com citação, e o Plano de Dados Abertos 2021–2023, que o dá como sigiloso.

## Limitações

Sem vazão, capacidade, diâmetro, pressão, faseamento, custo monetário ou
viabilidade legal, ambiental ou de engenharia.
