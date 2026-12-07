# Alertas de Dois Emissores Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Incluir alertas estaduais e alertas nacionais explicitamente destinados ao Espírito Santo em todos os fluxos, sem modificar registros de outros emissores.

**Architecture:** Um módulo compartilhado define a elegibilidade pelo `senderName` e `areaDesc`; coleta, dashboard e sincronização Sheets reutilizam a regra. A deduplicação continua usando emissor normalizado + identificador.

**Tech Stack:** Python, unittest, Google Sheets API/connector.

**Spec:** `docs/superpowers/specs/2026-12-07-alertas-multiplos-emissores-design.md`

## Global Constraints

- O emissor estadual é aceito pelo nome normalizado.
- O emissor nacional só é aceito quando `areaDesc` contém `/ES`.
- Outros emissores não entram na coleta e não são removidos nem bloqueiam a planilha.
- Geometrias continuam recortadas à porção continental do ES.

## Review Focus

- Alertas nacionais sem `/ES` e outros emissores não entram no dashboard/fila.
- `/ES` em limites de palavra, caixa e espaços não causa falso positivo em outra UF.
- IDs iguais de emissores diferentes permanecem distintos.
- Linhas existentes de emissores não elegíveis são preservadas e não interrompem sincronização.
- Alertas estaduais atuais continuam com o comportamento anterior.

---

### Task 1: Centralizar a elegibilidade

**Files:** Create `scripts/alert_scope.py`; create `tests/test_alert_scope.py`.

- [x] Escrever testes para emissor estadual, nacional com `/ES`, nacional sem `/ES`, outro estado e outro emissor.
- [x] Rodar os testes e confirmar falha pelo módulo/função ausente.
- [x] Implementar `is_es_alert(alert: dict) -> bool`, normalizando nomes e verificando `/ES` em `areaDesc` somente para o emissor nacional.
- [x] Rodar os testes até passar.

### Task 2: Aplicar a política na coleta e no dashboard

**Files:** Modify `scripts/idap_daily_maps.py`, `scripts/build_dashboard.py`, `.github/workflows/idap_daily_maps.yml`, `scripts/run_production.ps1`, `scripts/run_fake_idap_test.ps1`; add focused collector/dashboard tests.

- [x] Testar que a coleta conserva alertas nacionais ES e exclui nacionais sem `/ES` e emissores desconhecidos.
- [x] Testar que o parser junta `areaDesc` e geometrias de todas as tags `<area>` CAP e a regra nacional detecta `/ES` em qualquer uma delas.
- [x] Testar que o dashboard inclui ambos os emissores aceitos e mantém o emissor original nos dados publicados.
- [x] Substituir filtros locais por `is_es_alert` para leitura do feed, histórico e dados do dashboard; deduplicar o histórico por emissor + ID.
- [x] Usar execução por módulo nos scripts para carregar a regra compartilhada.
- [x] Rodar os testes focados.

### Task 3: Aplicar a política no registro Sheets

**Files:** Modify `scripts/sheets_registry.py`, `scripts/sync_alerts_sheets.py`, `tests/test_sheets_registry.py`, `tests/test_sheets_sync.py`.

- [x] Testar chave emissor + ID para ambos os emissores e rejeição de alerta nacional sem `/ES`.
- [x] Testar que linhas de emissores não elegíveis continuam intactas e não bloqueiam inserções elegíveis.
- [x] Usar a elegibilidade compartilhada na fila e preservar indexação distinta por emissor + ID.
- [x] Atualizar os testes locais existentes que esperavam aceitar apenas o emissor estadual.
- [x] Rodar os testes de registry/sync.

### Task 4: Documentar e validar o fluxo

**Files:** Modify `README.md` e `docs/google-sheets-setup.md`.

- [x] Documentar os dois emissores e o requisito `/ES` para o emissor nacional.
- [ ] Rodar a suíte completa, validar o `pyproject.toml` e `git diff --check`.
- [ ] Revisar o diff e confirmar que não há remoção ou reescrita de dados alheios.

### Task 5: Restaurar os cinco registros existentes

**Files:** Planilha `ALERTAS CEPDEC / IDAP`, aba `Página1`, colunas A:M.

- [x] Revalidar IDs e colunas na revisão 314 e reler o intervalo vivo e metadados da tabela.
- [x] Inserir apenas os cinco IDs ausentes nas posições cronológicas, copiando estrutura existente sem alterar demais linhas.
- [x] Ler novamente as linhas restauradas e confirmar que os cinco IDs são únicos e que os totais mudaram em cinco.
