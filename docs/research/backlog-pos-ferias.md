# Próximos passos levantados em 26/12/2026

Não substitui o plano v3 (fora do repositório) nem o `STATUS.md`. Lista o que foi visto na conferência desta data.

## Pode ser feito sem decisão do responsável

| Item | Entrega | Observação |
|---|---|---|
| M7 no portal | levar as curvas e o tornado de `docs/results/m7` para a visão Modelar | exige mudar o wheel e a interface, e validação visual |
| M7, faixas | procurar fonte para taxa de desconto e fator de localização, hoje fora da sensibilidade | proposta, sem aplicar |
| Teste no navegador | instalar Playwright e rodar `tests/smoke` | hoje são pulados; instalar dependência pede autorização |
| Tempo de transporte | feito em 26/12: fontes em `data/assumptions/transport-time.json` e tempo no "Resumo das rotas" do portal | falta validação visual, aceite do ADR-0041, fonte brasileira e tornar os valores editáveis |
| Raiz dos dados | documentar `GEOINFRA_DATA_ROOT` no `.env.example` e na METHODOLOGY | o `.env.example` está bloqueado para o assistente |

## Depende do responsável

- Aceite dos ADR-0028 a 0031 e do ADR-0041.
- Validação visual do Modelar dinâmico no navegador.
- Envio das consultas `NOT_SENT` (Petrobras, CPLA, CECAV, produtores, ANP).
- Push e revisão das branches `chore/data-root` e `feat/transit-time`.
- M8 (Relatório Técnico 1, prazo 29/03/2027): o assistente pode redigir o rascunho; o texto final é do responsável.

## Limites que continuam

Nenhuma rota aprovada, nenhum custo brasileiro validado, capacidade de recebimento da REPLAN e especificação do CO₂
desconhecidas.

## Fontes levantadas em 27/12/2026

- **Taxa de desconto:** 7,63% ao ano, em termos reais, é o WACC da ANP para o transporte de gás natural no ciclo
  2026-2030 (Decisão de Diretoria 835/2025; Nota Técnica 6/2025/SIM-CTR/SIM/ANP-RJ, SEI 5561426, item 123). Usar para
  duto de CO₂ é **HIPÓTESE**. Texto conferido na
  [nota técnica](https://www.gov.br/anp/pt-br/assuntos/consultas-e-audiencias-publicas/consulta-audiencia-publica/2025/arquivos-consultas-audiencias-publicas-2025/cp-12-2025/sei-5561426-nota-tecnica-6.pdf).
- **Fator de localização Brasil:** não encontrei valor atual de acesso livre; as séries vistas (S&P Global PEP, Intratec)
  são pagas. Segue fora da sensibilidade.
