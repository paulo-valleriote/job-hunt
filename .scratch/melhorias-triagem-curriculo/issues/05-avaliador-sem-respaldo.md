# 05: Avaliador aponta afirmações sem respaldo

**What to build:** O avaliador, separado de quem escreve, devolve também `sem_respaldo` (frase e motivo). Enquanto a última versão tiver itens, o ciclo revisa (dentro do teto), e só uma versão limpa pode ser entregue.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] `sem_respaldo` é obrigatório na validação, com frase e motivo em cada item
- [ ] `decidir`: atingido o teto, parar; senão, última versão com `sem_respaldo` pede revisão, mesmo com a nota no alvo
- [ ] A finalização escolhe a melhor nota entre as versões limpas (empate: a mais antiga)
- [ ] Sem nenhuma versão limpa, a finalização falha, lista frases e motivos e não copia currículo
- [ ] As instruções do `/curriculo` pedem o campo ao avaliador, citando métrica no escopo errado e resultado na causa errada, e dizem que a palavra final é dele
- [ ] Quem revisa recebe `sem_respaldo`
- [ ] Pastas de currículo antigas continuam legíveis na UI
