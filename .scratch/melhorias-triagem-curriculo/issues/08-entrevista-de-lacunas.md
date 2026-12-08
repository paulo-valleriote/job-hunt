# 08: Entrevista de lacunas na triagem

**What to build:** A triagem pergunta, para cada lacuna, "já fez? onde? o quê?" e grava a resposta no perfil. O `/curriculo` só roda quando toda lacuna tem resposta ou está marcada como "não respondida".

**Blocked by:** 03, 07

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] Cada lacuna traz requisito, tipo (obrigatório ou diferencial) e situação ("não tenho", "não está registrado" ou "não respondida"); a validação recusa lacuna sem esses dados e aceita a declaração explícita de que não há lacunas
- [ ] A resposta é gravada por um subcomando de script, com tipo: experiência profissional, projeto pessoal, conhecimento ou não tenho
- [ ] Respostas positivas vão para os adendos, com data, tipo, onde, o quê e a origem "informado pelo usuário"; "não tenho" vai para "Lacunas conhecidas"
- [ ] Em perfil com CRLF e LF misturados, só o trecho inserido muda
- [ ] Lacuna já registrada em "Lacunas conhecidas" não é perguntada de novo
- [ ] O gate do `/curriculo` é uma checagem de script que falha com lacuna "não está registrado"; vaga sem triagem é triada antes
- [ ] Na triagem sem interação (`claude -p`, usada pela UI) não há perguntas: salva como "não está registrado" e o `/curriculo` faz a entrevista
- [ ] O modelo não completa "onde" nem "o quê": só grava o que o usuário disse
