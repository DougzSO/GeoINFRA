# Lote 10B — busca de uma segunda fonte emissora no Espírito Santo

Data: 13/12/2026. Leitura assistida por IA, sem revisão especializada.

## Resultado — investigação encerrada em 13/12/2026

**Concluída sem fonte quantitativa adicional qualificada.** Nenhuma segunda
instalação tem, até agora, oferta capturável suficientemente fundamentada.

A Samarco (Ubu) tem emissão de combustão declarada de 558–567 kt (2023–2025),
mas a taxa de captura é **desconhecida**: percentuais de siderurgia ou cimento
não se aplicam à pelotização. ArcelorMittal e Suzano seguem candidatas sem
oferta; Mizu e Holcim, sem oferta. Os dados originais não foram alterados.

## Base oficial usada

IBAMA, RAPP, formulário de fontes energéticas (dados abertos), arquivo de
213.363.968 bytes lido em 13/12/2026, SHA-256
`d73584260ab0b0ecc438d1748215f2b22084c5e6dcbbdce7e1dd877f7d7546bc` (não
versionado). Extrato das instalações citadas:
`data/assumptions/emitter-rapp-extract.csv`.

Limites da base: CO₂ (não CO₂e) calculado por fatores padrão a partir do
combustível declarado; **não inclui emissões de processo**; biomassa aparece com
CO₂ zero; é autodeclarada e tem valores implausíveis (há registros de centenas de
Mt em empresas pequenas), então cada valor precisa ser conferido.

## Instalações

| Instalação | Dado oficial | Ano | Origem do carbono | Faixa de captura | Situação |
|---|---|---|---|---|---|
| ArcelorMittal Tubarão | não há por instalação | — | fóssil | siderurgia | divergência **não resolvida** |
| Suzano Aracruz | 141–223 kt (combustão fóssil) | 2021–2025 | fóssil; biogênica não informada | celulose | divergência **não resolvida** |
| Samarco Ubu (Anchieta) | 558–567 kt (combustão) | 2023–2025 | fóssil | **não há para pelotização** | emissão utilizável; oferta capturável não |
| João Santos | 130–167 kt (combustão) | 2021–2025 | fóssil | cimento | já é a fonte do cenário |

### ArcelorMittal Tubarão

- O relatório de sustentabilidade 2024 traz apenas o total da ArcelorMittal
  Brasil (escopo 1: 16,8 / 22,0 / 23,6 Mt CO₂e em 2022–2024), que abrange várias
  usinas e minas.
- O `E1_tCO2e` da camada (14,75 Mt, rótulo FGV GHG Protocol 2021) tem a ordem de
  grandeza de um total da empresa, não de uma usina. **Hipótese**: o relatório de
  2021 não foi obtido e o registro da FGV não foi consultado.
- No RAPP, o CNPJ 17.469.701/0104-82 declara quase só GLP (até 2 kt) e
  eletricidade; o carvão redutor não aparece.
- A coqueria no local (SunCoke, CNPJ 07.114.605/0001-52) declara carvão que daria
  5,4–6,0 Mt, mas grande parte desse carbono segue no coque. Não é emissão de
  chaminé e não foi somado.

### Suzano Aracruz

- O RAPP confirma que o zero da camada está errado para a parcela fóssil.
- A captura IEAGHG em celulose incide sobre o gás da fábrica, majoritariamente
  biogênico. Aplicá-la só à parcela fóssil seria incorreto, e a biogênica por
  unidade não foi encontrada (os indicadores da Suzano consultados são
  consolidados).

### Samarco Ubu

- Valor por CNPJ e município, estável em 2023–2025 (2021: 393 kt; 2022: 169 kt).
  Coque de petróleo é a maior parcela.
- Coerência: o escopo 1 da Samarco como empresa é 732–866 kt CO₂e (2023–2025);
  não há detalhe por instalação.
- Não está na camada 2 do IPR para o ES, não é origem de corredor, e pelotização
  não está entre os setores com faixa de captura registrada.

### Outras

Vale (pelotização em Vitória) tem registros repartidos entre vários CNPJs, com
saltos de três ordens de grandeza no gás natural entre anos: não utilizável sem
revisão. Petrobras e termelétricas têm valores menores ou intermitentes.

## Condições para reabrir

Só com evidência nova, por exemplo: referência rastreável de captura em
pelotização; inventário por instalação da ArcelorMittal Tubarão; ou CO₂
biogênico e fóssil da unidade de Aracruz. Não é tarefa pendente.

## Fontes

| Fonte | SHA-256 do arquivo lido |
|---|---|
| ArcelorMittal Brasil, relatório de sustentabilidade 2024 | `ef2fc19a54e477775370ccb3a3a2c5ab75672c7cf171e90f9113c27a02dd89be` |
| Samarco, relatório de sustentabilidade 2025 | `83e8ee1e064e545910e93fec0f650bb2b3e9080c1620b95b030cb1d20bdb54d6` |
| IBAMA, RAPP fontes energéticas | `d73584260ab0b0ecc438d1748215f2b22084c5e6dcbbdce7e1dd877f7d7546bc` |
