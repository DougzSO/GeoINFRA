# Lote 8D — classificação revisada e aba Modelar (piloto ES)

Data: 13/12/2026. Base: commit `329917c`. Método:
[ADR-0008](../decisions/ADR-0008-classification-reasons-and-heritage.md).
Commit e publicação autorizados pelo responsável em 13/12/2026.

Triagem espacial. Não conclui viabilidade técnica, econômica ou ambiental e não
é parecer jurídico.

## O que mudou

- Nenhuma rota foi recalculada: as 36 geometrias são as da 8C.
- As 36 alternativas são **corredores terrestres preliminares, modal ainda não
  definido** (3 origens × 2 destinos × 6 cenários).
- 36 passam de `RESTRICTED` para “Requer avaliação específica”, com motivos
  separados; nenhuma nas demais classes.
- Aba Modelar em português: nova tabela, filtro por condicionante, ficha com
  evidências e limitações e cenários nomeados.
- Posições de sítios arqueológicos e cavernas retiradas da camada pública.

## Alternativas por motivo (de 36)

| Natureza | Motivo | Alternativas |
|---|---|---:|
| Manifestação ou consulta | UC de uso sustentável | 27 |
| Manifestação ou consulta | Zona de amortecimento estadual | 10 |
| Condicionante | APP declarada no CAR | 36 |
| Condicionante | Mata em regeneração | 36 |
| Condicionante | Mata nativa | 27 |
| Condicionante | APA | 10 |
| Interferência | Requerimento de lavra ou licenciamento | 32 |
| Interferência | Título minerário de produção | 30 |

Nenhuma cruza UC de proteção integral, RPPN, monumento natural, manguezal,
terra indígena ou quilombo. Várias interseções são menores que a célula de
250 m e aparecem sinalizadas na ficha. O detalhe por alternativa está em
[v8D/corridors.csv](../../data/networks/pilot_es_hypothetical/v8D/corridors.csv).

## Artefatos

| Caminho | Conteúdo |
|---|---|
| `data/networks/pilot_es_hypothetical/v8D/` | resultados, geometrias e `manifest.json` (hashes 8B, 8C e 8D) |
| `site/static/data/modelar/pilot-es-8d/` | metadados, corredores e restrições do portal |
| `site/static/data/modelar/pilot-es/` | camadas inalteradas reaproveitadas (estado, rios, APP, rasters, traçados 8B) |

Reprodução, sem ler `data/raw/`:

```powershell
.\.venv\Scripts\python.exe scripts\build_modelar_8d.py
```

`export_modelar_data.py` é o exportador da 8C e não deve ser executado sobre os
arquivos preservados.

## Proveniência da retirada

Da camada de restrições saíram 1.429 feições (IPHAN e ICMBio/CECAV). O original
foi movido sem alteração para
`data/interim/pilot_es/portal_8C/constraints.geojson`; os dados-fonte em
`data/raw/` não mudaram. Contagens por linha da auditoria ficam em
`data/interim/pilot_es/audit_etapa1_full/`. Por isso a 8C não é mais servida
integralmente por `site/`; ela é recuperável pelo commit `329917c`.

## ADI 7913 (STF)

Consulta em 13/12/2026 em
<https://portal.stf.jus.br/processos/detalhe.asp?incidente=7468448>: acesso
automatizado recusado (HTTP 403). Andamento não confirmado; não se afirma que
exista decisão de mérito.

## Verificações

- `pytest`: 117 testes aprovados (9 novos, incluindo a proteção contra
  republicação de registros sensíveis).
- `ruff check .`: sem erros.
- Hugo: build de produção concluído; sem geometrias sensíveis na saída.
- Interface conferida por captura em navegador sem interface. Cliques, filtros e
  camadas opcionais não foram testados interativamente; celular não testado.
- `ruff format --check` do repositório e validação do catálogo: não executados
  (catálogo não mudou).

## Pendências

- O histórico do Git mantém o arquivo anterior.
- ADI 7913, RTDT consolidado, vigência das normas de cavernas e revisão
  especializada da matriz.
- Indicadores sem dados: geotecnia, fundiário, servidões, população, cruzamentos
  viários e custos.

## Próxima etapa

Lote 9 — TTEA, depois da revisão da 8D.
