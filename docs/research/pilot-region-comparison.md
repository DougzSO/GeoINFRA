# Lote 7B: comparação Espírito Santo × Paraná

**Data:** 13/12/2026. **Estado:** concluída; Espírito Santo escolhido como piloto
principal e Paraná como segundo caso
([ADR-0004](../decisions/ADR-0004-pilot-region.md)). **Fonte única desta triagem:** PUCRS. Instituto do Petróleo e dos
Recursos Naturais. Plataforma GIS CCUS Brasil. Porto Alegre: IPR, 2024.

Valores completos em [pilot-region-indicators.csv](./pilot-region-indicators.csv),
gerados por `scripts/compare_pilot_regions.py`. São indicadores derivados de uma
compilação de terceiros, sem validação independente. Não são rotas, capacidades
operacionais nem resultados de viabilidade.

## Método

- Recorte por estado: ponto dentro do limite estadual (camada 21, simplificada em
  cerca de 100 m). Concorda com a UF declarada em cerca de 99% dos registros que
  têm os dois. Unidades no mar ficam fora dos estados.
- Emissores: somente as camadas de unidades (2–6 e 1375). As camadas "Emissões"
  repetem esses registros.
- Distância: geodésica, do emissor com CO₂ maior que zero à borda do polígono
  candidato mais próximo (zero se dentro). Exclui unidades de óleo e gás, que
  ficam sobre os próprios campos. É linha de base, não rota.
- Dutos: feições com ao menos um vértice no estado, sem recorte de extensão.
- Rede: soma de `Exten_km` por `UF` declarada, separando o que está em operação.

## Resultado

| Indicador | Espírito Santo | Paraná (estado) |
|---|---:|---:|
| Indústria de difícil abatimento: unidades (CO₂ zerado) | 4 (0) | 13 (9) |
| CO₂ dessa indústria, kt | 1.990 | 3.603 |
| Termelétricas: CO₂ / biogênico, kt | 795 / 332 | 71 / 1.029 |
| Usinas de biocombustível: CO₂ biogênico, kt | 349 | 3.328 |
| Soma do CO₂ não biogênico + usinas de biocombustível, kt | 3.274 | 7.003 |
| Depletados na bacia homônima: CO₂ declarado, kt | 504.572 | 7.143 |
| Registros de campos na bacia homônima | 60 | 2 |
| Polígonos de água salina na plataforma | 0 | 5 (supersequências) |
| Distância mediana ao campo mais próximo, km | 53 | 181 |
| Distância mediana à água salina, km | sem camada | 0 |
| Gasodutos que tocam o estado (transporte) | 63 (11) | 5 (2) |
| Oleodutos que tocam o estado | 16 | 5 |
| Portos / terminais ferroviários | 19 / 32 | 15 / 14 |
| Ferrovia em operação, km declarados | 517 | 2.267 |
| Rodovia existente, km declarados | 1.503 | 5.807 |
| Projetos CCUS registrados | 0 | 0 |

## Revisão dos dados de emissores (Lote 8B, 2026-12-13)

Os valores da tabela acima são os publicados pela fonte e não foram substituídos.

| Ressalva | Espírito Santo | Paraná |
|---|---:|---:|
| Registros com CO₂ zero e escopo 1 não nulo (camadas 2 e 3) | 1 | 11 |
| Escopo 1 desses registros, kt CO₂e | 374 | 7.835 |
| Pares de usina em camadas 4 e 5 (cogeração repetida se somadas) | 2 | 10 |

A soma de 7.003 kt do Paraná omite emissores que declaram escopo 1, portanto
não serve para concluir que a diferença entre os estados é a mostrada. O escopo
1 é CO₂e e não substitui CO₂. No Espírito Santo, a ArcelorMittal (5,3 kt) é
incompatível com o escopo 1 do próprio registro (14.752 kt CO₂e), de modo que o
total de 1.990 kt da indústria também não é utilizável para dimensionamento. A
escolha do Espírito Santo como piloto principal foi mantida. Detalhes em
[emissions_issues.csv](../../data/networks/pilot_es/emissions_issues.csv).

## Critérios do plano (seção 7.1)

| Critério | Espírito Santo | Paraná |
|---|---|---|
| Emissores com localização e volume | Poucos, com poucas lacunas | Mais numerosos; muitos CO₂ zerados |
| Sumidouros com evidência geológica | Campos com CO₂ declarado, método não informado | Água salina sem capacidade nestas camadas; campos pequenos |
| Infraestrutura avaliável | Densa em dutos, em grande parte de escoamento | Rede terrestre extensa, poucos dutos |
| Possibilidade de conexão | Distâncias curtas; destino frequentemente marítimo | Armazenamento sob os emissores, ainda não caracterizado |
| Restrições ambientais | Não avaliadas | Não avaliadas |
| Parâmetros econômicos | Nenhum | Nenhum |
| Cobertura temporal e termos | Sem ano-base; uso não comercial | Idem |

## Recomendação

Usar o **Espírito Santo** no primeiro experimento integrado e manter o **Paraná**
como segundo caso. Motivos: conjunto pequeno e legível de emissores industriais
(4 unidades, todas com CO₂ informado), sumidouros com quantidade declarada,
distâncias curtas e gasodutos existentes para testar topologia. O Paraná tem
volume maior e é o caso natural para BECCS e aquífero salino, mas hoje faltam
capacidade do reservatório e CO₂ de boa parte dos emissores.

Riscos dessa escolha: o método de `QteCO2_kt` é desconhecido, boa parte do
armazenamento é marítima e os gasodutos de escoamento não são candidatos
automáticos a transporte de CO₂.

## Lacunas antes do Lote 8A

1. Ano-base, unidade e método das emissões; significado dos valores zero.
2. Método e premissas de `QteCO2_kt`; taxa de injeção não informada.
3. Capacidade para os aquíferos salinos do Paraná (Amarante et al., 2024, é
   triagem, não capacidade).
4. Restrições ambientais e territoriais por recorte (camadas 275–293 ou fontes
   oficiais).
5. Parâmetros técnico-econômicos com fonte.
6. Outras regiões (por exemplo, São Paulo e Rio de Janeiro) não foram avaliadas.
