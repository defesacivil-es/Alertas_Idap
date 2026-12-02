# Google Sheets: alertas retidos por alteracao de colunas

## Diagnostico em 02/12/2026

A aba de producao tinha 13 colunas, incluindo `Tipo de Envio` entre `Nivel` e
`Emissor`. O sincronizador publicado validava uma lista fixa de 12 colunas,
gerando ValueError antes de qualquer inclusao. Como a etapa usava
continue-on-error para preservar a publicacao do dashboard, o workflow inteiro
aparecia verde apesar da falha no Sheets.

Evidencias: execucoes 46541344426 (30/11 no horario de Brasilia), 46774812276
(01/12 em Brasilia) e 46936171205 (02/12), com erro na etapa de sincronizacao.
Fonte: logs do GitHub e leitura direta da planilha; nao foi inferido a partir
da ausencia de poligonos no mapa.

A fila persistida continha 92 candidatos: 88 ja registrados e quatro ausentes.
A planilha continha 344 alertas antes da recuperacao.

| ID | Emissao (Brasilia) |
| --- | --- |
| 201310/2026 | 30/11/2026 16:07:43 |
| 201508/2026 | 01/12/2026 13:45:38 |
| 201563/2026 | 01/12/2026 17:32:07 |
| 201568/2026 | 01/12/2026 18:07:46 |

Os quatro estavam preservados na fila e no historico. Nao foram descartados
pela retencao do RSS. O campo de canal na fonte desses quatro era `Google`;
isso nao comprova envio por SMS, WhatsApp ou Cell Broadcast.

## Correcao

- Mapear colunas obrigatorias pelos seus titulos normalizados, nao por posicoes.
- Aceitar novas colunas com titulo e reordenacoes sem alterar linhas existentes.
- Preencher `Tipo de Envio` pela regra operacional confirmada pelo usuario:
  Severo/Extremo = Cell Broadcast; demais niveis = SMS/WhatsApp. Essa classificacao
  nao representa comprovacao de entrega pela operadora. Colunas adicionais
  desconhecidas ficam vazias somente nas novas linhas.
- Manter a recusa segura para titulos vazios/duplicados, campos obrigatorios
  ausentes e chaves duplicadas nos registros.
- Acrescentar linhas com largura compativel com a estrutura lida na planilha.
- Preservar channel_list na fila e completa-lo pelo historico quando ausente.
- Exibir erro diagnostico de schema sem dados de alertas/credenciais nos logs.
- Sinalizar falha no resultado global do workflow por um job independente,
  mantendo o deploy do dashboard independente dessa sinalizacao.

Nao ha garantia contra edicao humana simultanea entre leitura e escrita de
cabecalhos. Evitar alterar a estrutura durante uma execucao em andamento.

## Validacao e Recuperacao

Testes cobrem o caso real de 13 colunas, novas colunas de anotacoes, ordem
invertida, retentativa sem duplicidade, schema invalido e job de falha separado.
Publicacao e reexecucao autorizadas pelo usuario. Os dados existentes nao devem
ser sobrescritos: a reconciliacao deve reconhecer 88 candidatos ja presentes
e inserir apenas os quatro IDs ausentes.

Confirmacao em producao: workflow 46940670524 terminou com sucesso, registrando
`inserted=4`, `already_present=88`, `pending=0`, `warnings=0`. A leitura posterior
confirmou 348 IDs unicos, os quatro IDs recuperados e todos os 344 registros
anteriores identicos ao snapshot anterior ao reparo. A fila remota ficou vazia.
