# 02: Rodada aceita `requisitos` em lista

**What to build:** A gravação da Rodada aceita `requisitos` como texto ou como lista de textos (o formato que a leitura do LinkedIn devolve), sem `TypeError`.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] `requisitos` em lista é gravado, com os itens juntos numa linha
- [ ] Lista vazia não deixa separador sobrando
- [ ] Outros tipos são recusados com mensagem, sem gravar nada
- [ ] Teste pela linha de comando cobre os casos acima
