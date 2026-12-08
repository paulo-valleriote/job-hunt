# 07: Texto da vaga salvo uma vez e resolvido por número

**What to build:** A triagem grava a descrição da vaga em `private/vagas/`. `/triagem N` e `/curriculo N` resolvem o número da última busca e reaproveitam o texto, inclusive numa sessão nova.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] O texto fica associado ao link normalizado; sem link, a empresa e cargo
- [ ] Um mesmo subcomando resolve número, link ou texto para os dois comandos
- [ ] Para um número, devolve o link e, se existir, o caminho do texto salvo
- [ ] Número sem arquivo de busca ou fora da lista dá erro com mensagem
- [ ] Numa execução separada, o número de uma vaga já triada devolve o texto salvo
- [ ] O texto só é pedido ao usuário quando não está salvo e o link não abre
- [ ] A tela Vagas da UI continua funcionando
