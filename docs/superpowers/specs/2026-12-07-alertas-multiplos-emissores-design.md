# Alertas de Dois Emissores para o Espírito Santo

## Objetivo

Monitorar alertas IDAP da Defesa Civil Estadual do Espírito Santo e da Defesa Civil Nacional sem perder alertas nacionais referentes ao ES nem interferir em registros de outros emissores existentes na planilha.

## Política de escopo

- Aceitar `senderName` equivalente a `Defesa Civil Estadual do Espírito Santo`.
- Aceitar `senderName` equivalente a `Defesa Civil Nacional` somente quando `areaDesc` contiver a indicação `/ES` (sem distinção entre maiúsculas/minúsculas e tolerando espaços ao redor da sigla).
- Rejeitar outros emissores e alertas nacionais sem referência explícita a `/ES`.
- Aplicar a mesma função de elegibilidade à coleta, histórico, mapa/dashboard e fila do Sheets.
- Manter a chave de deduplicação como emissor normalizado + ID.
- Nunca apagar nem alterar linhas existentes de outros emissores na planilha; elas não devem bloquear gravações elegíveis.
- Geometrias continuam limitadas à porção continental do Espírito Santo.

## Abordagens consideradas

1. Centralizar a elegibilidade em um módulo compartilhado e reutilizá-lo em todos os fluxos. Escolhida para evitar filtros divergentes.
2. Repetir a regra em cada módulo. Menor mudança inicial, mas aumenta risco de inconsistência.
3. Aceitar todo alerta nacional e filtrar somente depois da captura. Rejeitada porque ampliaria indevidamente o escopo da coleta e da planilha.

## Fora de escopo

- Alertas nacionais de outros estados ou sem `/ES` em `areaDesc`.
- Alterar a estrutura ou apresentação da planilha.
- Apagar ou reescrever registros existentes.

## Recuperação

Restaurar os cinco registros da Defesa Civil Nacional removidos da aba `Página1`, usando a revisão anterior à remoção, conservando os outros dados e a ordem cronológica.
