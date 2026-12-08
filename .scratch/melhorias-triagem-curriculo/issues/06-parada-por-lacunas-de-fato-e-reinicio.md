# 06: Ciclo para em lacunas de fato e pode ser reiniciado

**What to build:** O avaliador separa `lacunas_de_fato` (que substitui `lacunas`) de `problemas_de_redacao`. Quando só restam lacunas de fato, o ciclo para sem gastar revisões. Quando entram fatos novos, um comando reinicia o ciclo sem apagar as versões anteriores.

**Blocked by:** 05

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] Os dois campos são obrigatórios na validação
- [ ] `decidir` aplica a primeira regra que valer: (1) teto atingido: parar; (2) última versão com `sem_respaldo`: revisar; (3) nota no alvo: parar; (4) há `lacunas_de_fato` e nenhum `problemas_de_redacao`: parar, em qualquer avaliação; (5) nota não melhorou: parar; (6) revisar
- [ ] Há teste para cada regra e para a ordem entre elas
- [ ] O relatório de nota mostra o motivo da parada e as lacunas de fato
- [ ] Quem revisa recebe `problemas_de_redacao` e nunca `lacunas_de_fato`
- [ ] O subcomando de reinício arquiva as versões atuais numa pasta numerada; rodar duas vezes não sobrescreve nada
- [ ] O Guardrail 8 do `CLAUDE.md` fica: "Ciclo de revisão: avaliador separado de quem escreve; nota-alvo 8.5; máximo 3 revisões; parar se não melhorar ou se o que falta para o alvo forem só lacunas de fato; entregar a de melhor nota entre as versões sem afirmação sem respaldo (se não houver nenhuma, não entregar)." (texto já aprovado)
- [ ] Pastas de currículo antigas continuam legíveis na UI
