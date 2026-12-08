# 01: Alvo com todos os testes e pre-commit

**What to build:** Um único alvo do `make` roda todos os testes (Python e shell) e mostra qual falhou. Um pre-commit versionado roda esse alvo e barra o commit em caso de falha; o `make setup` o ativa. Sem CI.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] Um alvo do `make` roda todos os testes existentes, sem rede e sem depender de `private/` real
- [ ] A saída identifica o teste que falhou e o código de saída é diferente de zero
- [ ] O pre-commit fica numa pasta versionada de hooks e é ativado pelo `make setup`, de forma idempotente
- [ ] Um commit com teste quebrado é barrado (verificado num repositório temporário)
- [ ] Testes que já falhavam antes deste ticket são relatados ao usuário, não silenciados
