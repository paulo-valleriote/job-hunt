# 11: LinkedIn no cabeçalho e projetos formatados

**What to build:** O PDF imprime o LinkedIn além do portfólio, separa cada projeto mesmo sem destaques e mostra a URL de cada um. O ajuste é feito sobre o `.tex` gerado, porque `vendor/` não é versionado.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] O cabeçalho imprime o LinkedIn quando ele está no `resume.json`, sem duplicar o portfólio
- [ ] Projetos sem destaques saem separados, um por bloco
- [ ] A URL do projeto é impressa
- [ ] Caracteres especiais de LaTeX em URLs não quebram a compilação
- [ ] `vendor/` não é alterado
- [ ] Testado com uma saída fictícia no formato do gerador e conferido uma vez com o gerador real e dados fictícios
