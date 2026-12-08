# 04: Anti-invenção cobre projetos, glossário, telefone e links

**What to build:** A descrição de projeto passa a ser checada, termos em inglês verdadeiros deixam de ser reprovados contra o perfil em português, e telefone ou link que não está no contato do perfil bloqueia a entrega.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] Fato inventado na descrição de um projeto é reprovado
- [ ] "Integrations", "Solutions", "Data structures", "Algorithms", "Unit testing", "Integration testing", "System integration" e "In Progress" passam quando o equivalente em português consta no perfil
- [ ] Cada um desses termos continua reprovado quando o equivalente não consta (um teste negativo por termo)
- [ ] "Solutions" em título segue a mesma regra, sem exceção
- [ ] Telefone é comparado só pelos dígitos; links, sem protocolo, `www` e barra final
- [ ] Telefone ou link ausente do contato do perfil bloqueia a entrega
- [ ] A documentação do script deixa de listar telefone e links como não validados
