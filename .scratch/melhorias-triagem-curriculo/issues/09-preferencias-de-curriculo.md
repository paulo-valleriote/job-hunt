# 09: Preferências de currículo no perfil

**What to build:** O perfil ganha a seção "Preferências de currículo", que o `/curriculo` aplica como regras de forma, nunca como fatos.

**Blocked by:** 03

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] A seção existe no modelo de perfil e no perfil real, preservando o fim de linha do arquivo
- [ ] Contém: 1 página; competências por categoria; telefone com código do país; portfólio e GitHub no cabeçalho; não usar o cargo-alvo como cargo atual; resumo com escala e interesse, sem afirmar experiência não comprovada
- [ ] As instruções do `/curriculo` mandam ler e aplicar a seção
- [ ] Nada do conteúdo dela é aceito como fato pela checagem
