# 03: Só seções de fatos contam no anti-invenção

**What to build:** O anti-invenção deixa de aceitar como fato o que o perfil registra como ausente, proibido ou como regra. As seções "Lacunas conhecidas", "Não Incluir", "Termos proibidos", "Certificações expiradas", "Preferências de currículo" e "Regras de comunicação" ficam fora da base de fatos.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] Termo presente só numa dessas seções é reprovado, inclusive em certificações e anos
- [ ] Títulos de seção são comparados sem acento e sem diferenciar caixa, inclusive com qualificador entre parênteses
- [ ] O mesmo termo presente numa seção de fatos continua aceito
- [ ] A checagem de termos proibidos e a de omissões continuam funcionando
- [ ] O modelo de perfil avisa que seção nova que não seja de fatos precisa entrar na lista
- [ ] Rodar a checagem no perfil real não gera reprovação inesperada; se gerar, relatar ao usuário sem copiar dados pessoais
