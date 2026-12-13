# Lote 8A: ativos e topologia do piloto no Espírito Santo

**Data:** 13/12/2026. **Fonte única deste lote:** PUCRS. Instituto do Petróleo e
dos Recursos Naturais. Plataforma GIS CCUS Brasil. Porto Alegre: IPR, 2024.
Dados de compilação de terceiros, sem validação independente.

Tabelas em [data/networks/pilot_es](../../data/networks/pilot_es/); regras em
[ADR-0005](../decisions/ADR-0005-connectivity-rules.md). Reprodução, a partir
do snapshot local de 13/12/2026:

```powershell
python scripts/build_pilot_network.py
```

## Resultado principal

**Nenhum emissor nem campo candidato tem conexão documentada com um duto.** A
rede declarada liga instalações de óleo e gás entre si. Não é possível calcular
rota fonte–sumidouro sobre infraestrutura existente com a evidência atual.

## Inventário

| Papel | Registros | Observação |
|---|---:|---|
| Emissores | 50 | 14 com CO₂ zero ou ausente |
| Candidatos a armazenamento (campos) | 60 | 40 em terra, 6 no mar, 14 sem indicação |
| Gasodutos | 63 | 58 existentes e 5 indicativos, conforme a fonte |
| Oleodutos | 16 | A camada não declara status |
| Processamento e pontos de entrega | 15 | 13 existentes, 2 indicativos |
| Terminais de óleo e gás | 6 | |
| Portos | 19 | |
| Terminais ferroviários | 32 | 29 declarados na EFVM, 3 na FCA |

### Emissores

| Camada | Unidades | CO₂ não biogênico, kt | CO₂ biogênico, kt |
|---|---:|---:|---:|
| 2, difícil abatimento | 4 | 1.989,5 | |
| 3, outras indústrias | 1 | 0 (zero na fonte) | |
| 4, biocombustíveis | 3 | | 349,2 |
| 5, termelétricas | 10 | 794,5 | 331,5 |
| 1375, óleo e gás | 32 | 197,9 | |

Ano-base e método não são declarados. **Não somar as linhas como total do
estado:** Lasa e Alcon aparecem nas camadas 4 e 5, possivelmente com parcelas
sobrepostas. A Suzano (camada 3) tem `CO2_kt` zero com escopo 1 não nulo. O
valor da ArcelorMittal (5,3 kt, origem `Calculado_`) parece baixo para uma
siderúrgica; foi mantido como na fonte e precisa de verificação.

### Destinos

Os 60 campos são candidatos pela bacia declarada. Não há capacidade por campo.
A camada 518 declara 504.571,64 kt para a bacia inteira, com método
desconhecido; o valor não foi distribuído entre os campos.

## Rede de dutos

| Serviço | Nós | Arestas | Componentes (nós) |
|---|---:|---:|---|
| Gás (`existing_declared`) | 53 | 46 | 25, 4, 4, 3, 3 e sete de 2 |
| Óleo (`not_declared`) | 20 | 15 | 10, 3, 3, 2, 2 |

`nodes.csv` tem ainda 50 nós de origem e 60 de destino, todos isolados.

- O maior componente de gás reúne a coleta em torno da UTGC, Fazenda Cedro e
  Lagoa Parda.
- GASCAV e Cacimbas–Vitória se encontram em EDG-TIMS; o GASCAC fica à parte e
  nenhum dos dois grupos alcança a coleta, porque a fonte nomeia Cacimbas de
  três formas.
- Os 5 gasodutos indicativos não declaram extremidades e não geram arestas.
- A rede de distribuição (ES Gás) também não as declara.

### Contradições geométricas

| Nó | Maior folga | Leitura |
|---|---:|---|
| Estação Coletora Fazenda Cedro | 13,0 km | As feições 309 e 317 declaram a estação como destino, mas uma extremidade fica a poucos metros da feição 306 (linha de 6" citada no nome delas); possível derivação não modelada |
| Estação Coletora de Lagoa Suruaca | 2,7 km | Extremidades próximas, porém distintas, na área do campo |

Entre os nós compartilhados, 17 são consistentes. Os demais não são
verificáveis (uma só aresta ou nó sem linha). Consistência não comprova conexão
operacional.

### Feições agrupadas

Dez pares de origem e destino têm mais de uma feição (por exemplo, GASCAV 95 e
124 km; GASCAC 103 e 162 km). No GASCAC, as feições 562 e 565, e 564 e 569, têm
geometria idêntica. Essas arestas ficam sem comprimento. Os valores declarados
estão em `declared_lengths_km`. `Cap_m3d` mistura formatos ("150" e
"20.000.000") e não deve ser usado sem confirmação.

## Rodovia, ferrovia, porto e hidrovia

| Modal | Situação no recorte | Arestas |
|---|---|---:|
| Rodovia | 1.503 km existentes e 216 km planejados | 0 |
| Ferrovia | 517 km em operação | 0 |
| Porto | 19 instalações; nenhuma ligação marítima declarada | 0 |
| Hidrovia | Sem trechos com `UF = ES` | 0 |

A camada 29 não preenche origem e destino dos trechos, e o `ID_trecho`
ferroviário é zero. Ligar segmentos exigiria inferência por proximidade, o que
este lote não faz. A associação terminal–ferrovia é atributo declarado, não
aresta.

## Candidatos não confirmados

`candidate_links.csv` separa: (a) possíveis aliases de uma mesma instalação,
revisados à mão; (b) concessões com o mesmo nome de um campo. São perguntas a
verificar, não conexões, e não entram no roteamento.

## Lacunas para o Lote 8B

1. Documentos que confirmem ou rejeitem os aliases e a derivação do GASCAV.
2. Fonte com topologia rodoviária e ferroviária (SNV do DNIT com códigos de
   trecho; declaração de rede da EFVM na ANTT).
3. Ligações fonte–rede e rede–sumidouro: documentar ou tratar como corredores
   **hipotéticos**, o que requer camadas de restrição ainda não avaliadas.
4. Capacidade por destino, ano-base das emissões e parâmetros econômicos.
5. Identidade persistente: `FID` é provisório.
6. Recorte: entram dutos com vértice no estado; trechos totalmente marítimos
   fora do polígono não foram capturados.
