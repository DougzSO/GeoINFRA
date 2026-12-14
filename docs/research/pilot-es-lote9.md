# Lote 9 — TTEA de transporte (primeiro módulo)

Data: 13/12/2026. Base: commit `aa16771`. Método:
[ADR-0009](../decisions/ADR-0009-ttea-basis-and-boundary.md). Parâmetros:
[registro de premissas](../economics/assumption-register.md).

Estado: `[DONE]` — escopo do primeiro módulo TTEA concluído.

`[DONE]` não significa que todos os modais estão implementados nem que os
resultados estão validados para o Brasil. Não houve revisão especializada, não há
parâmetro brasileiro e os modais de moedas ou anos diferentes não são comparáveis.

Estimativas de triagem para volumes e distâncias hipotéticos. Não são custos de
projeto nem de rotas do Espírito Santo, e não demonstram viabilidade.

## Cobertura por modal

| Modal | Método | Base | CAPEX/OPEX separados |
|---|---|---|---|
| Duto em terra | equação McCollum & Ogden; faixas baixa, central e alta | US$ 2005 | sim |
| Caminhão | tarifa linear Stolaroff et al. | US$, ano não declarado | não |
| Ferrovia | tarifa linear + 2 US$/t de operação de carga | US$, ano não declarado | não |
| Navio e duto marítimo | somente pontos publicados pela ZEP | EUR 2009 | não transcritos |
| Barcaça | **NÃO IMPLEMENTADA** (sem fonte adequada) | — | — |

LCOT do duto: `(CRF·CAPEX + O&M) / Q_entregue`, com `CRF = 0,15`,
`O&M = 2,5% do CAPEX` ao ano, fator de capacidade 0,80. Fator de localização 1,0
e fator de terreno 1,10 (faixa 1,00–1,30) são hipóteses.

## Duto, cenário central (US$ 2005/t)

| Volume (Mt/a) | Distância (km) | CAPEX (US$ milhões) | LCOT, CRF 0,15 | LCOT, 8% e 40 anos |
|---:|---:|---:|---:|---:|
| 1,0 | 100 | 34,5 | 6,03 | 3,75 |
| 2,5 | 180 | 92,2 | 6,46 | 4,02 |
| 2,5 | 500 | 292,6 | 20,48 | 12,74 |
| 5,0 | 200 | 132,4 | 4,64 | 2,88 |

A taxa de anualização muda o LCOT em cerca de 38%.

## Pontos de equilíbrio (só entre curvas da mesma base)

| Par | Volume | Distância | Método |
|---|---|---:|---|
| Duto marítimo × navio com liquefação (ZEP) | 2,5 Mt/a | ~317 km | interpolação linear |
| Duto marítimo × navio com liquefação (ZEP) | 20 Mt/a | ~1.471 km | interpolação linear |
| Caminhão × ferrovia (Stolaroff) | qualquer | ~30 km | tarifas lineares |

O equilíbrio caminhão × ferrovia **não deve ser usado para decidir**. Ele decorre
só dos 2 US$/t de operação de carga atribuídos à ferrovia, sem parcela equivalente
para o caminhão: as fronteiras não são iguais. A própria fonte diz que o caminhão
pode ser preferível só em distâncias muito curtas. Ramais são cobrados à parte
pela fonte, terminais e liquefação não são declarados, e não há efeito de escala.
Os slides do LLNL (Myers e Li, 2023), não reconferidos no fechamento, afirmam que
o caminhão é mais barato que a ferrovia abaixo de 500 milhas.

Nos pares da ZEP a fronteira também é assimétrica: o navio inclui a liquefação e
o duto não inclui a compressão na captura, o que favorece o duto.

## Conferência externa (não é validação)

Para 2,5 Mt/a e 180 km em terra, a ZEP publica 5,4 EUR/t (2009), cerca de 7,9
US$/t pelo câmbio do próprio relatório (0,683 EUR por US$). O modelo dá 6,46
US$/t (2005) com CRF 0,15 e 4,02 com 8% e 40 anos. Mesma ordem de grandeza; anos,
fronteiras e terreno diferem.

## Conferência nas publicações originais (13/12/2026)

Leitura direta dos PDFs, feita com assistência de IA; não substitui revisão
especializada. Os PDFs não são versionados.

| Fonte | Conferido | SHA-256 do PDF lido |
|---|---|---|
| Stolaroff et al. (2021), Tabela 2 e texto (p. 3–4) | caminhão 0,111 US$/t·km; ferrovia 0,044 US$/t·km + 2 US$/t; curta distância < 800 km e trens com mais de 75 vagões; ano do dólar não declarado para a tabela | `0d42dcaffc052d5b8b634e1885a7db94dd132d4fe7e4cd714100683f87b48082` |
| McCollum e Ogden (2006) | equações central, baixa e alta; CRF 0,15; O&M 2,5%; fator de capacidade 0,80; US$ 2005; 1.000–20.000 t/d e 100–500 km (seção III) | `e2464199bf4841d760555b362c7802b31574a6fc2e99eca3dc057458e8389879` |

Os pontos da ZEP já estavam `checked` e não foram relidos neste fechamento.

## Limitações

- A equação do duto foi obtida para 1.000–20.000 t/d e 100–500 km. Fora disso os
  resultados levam `*_outside_source_range`, o que inclui trechos curtos como os
  de vários corredores do piloto.
- As faixas baixa e alta combinam a equação de envelope dos estudos comparados
  com o fator de terreno baixo (1,00) ou alto (1,30), que é hipótese. Não são
  intervalo de confiança.
- Abaixo de cerca de 374 t/d a equação alta da fonte fica menor que a central;
  está fora da faixa de validade e sai sinalizado.
- Nenhum parâmetro é brasileiro.
- Caminhão: a tarifa da fonte inclui retorno vazio e 6% de margem, sem carga e
  descarga. Ferrovia: vale para trens com mais de 75 vagões, condição não
  verificada contra os volumes da grade.
- Em caminhão e ferrovia o ano do dólar é desconhecido (`not_stated`).
- Sem compressão, estações de bombeio, travessias, faixa de domínio ou
  licenciamento.

## Artefatos e reprodução

`data/ttea/`: `lcot_curves.csv`, `break_even.csv` e `manifest.json` (hashes das
entradas e das saídas).

```powershell
.\.venv\Scripts\python.exe scripts\run_ttea.py
```

## Pendências

1. Revisão especializada dos parâmetros.
2. Base monetária comum (índice de preços e câmbio citados) para comparar modais.
3. Fontes com CAPEX/OPEX de caminhão, ferrovia e barcaça, e custos brasileiros.
4. Compressão do duto (McCollum & Ogden, seção I).
5. Aplicar aos corredores depois da revisão dos pesos do 8C/8D.
