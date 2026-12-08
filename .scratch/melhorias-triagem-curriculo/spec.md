# Spec: melhorias na triagem e na criação de currículo

**Status:** ready-for-agent

> Origem: retrospectiva de uma rodada real de `/busca` → `/triagem` → `/curriculo` → `/enviei` (2026-12-08).
> Idioma: pt-BR; identificadores de código em inglês. Vocabulário do `GLOSSARY.md`: **Fonte**, **Catálogo Rebase**, **Rodada**.
> Este arquivo é versionado: não copie dados de `private/` para cá, para testes ou para commits.

## Problem Statement

Numa rodada real, o usuário refez o mesmo currículo várias vezes e gastou muita cota sem melhorar o resultado:

- Fatos verdadeiros não estavam no `profile_truth.md`, apareceram aos poucos e cada um exigiu refazer o currículo.
- A releitura feita por quem escreveu declarou "nada sem respaldo", e um avaliador separado depois achou uma métrica de escala e um resultado atribuídos de forma errada.
- O anti-invenção deixa um campo de projeto sem checar e reprova termos em inglês verdadeiros contra um perfil em português.
- O anti-invenção usa o perfil inteiro como fonte de fatos, inclusive as seções que registram o que o usuário não tem ou não quer no currículo.
- O ciclo de revisão fez 8 avaliações entre 5 e 6, porque faltavam requisitos obrigatórios que revisão nenhuma cobre. Para recomeçar com fatos novos, foi preciso renomear pastas à mão.
- O PDF saiu com problemas de layout sem aviso, sem o LinkedIn no cabeçalho e com projetos mal formatados.
- Preferências de currículo dadas pelo usuário se perdem entre sessões.
- O texto de uma vaga do LinkedIn só existia na conversa e precisava ser colado de novo.
- Não há alvo que rode todos os testes nem pre-commit.
- A gravação de uma rodada quebra com `TypeError` quando os requisitos vêm como lista.

## Solution

A triagem vira o momento em que os fatos são completados: cada lacuna é perguntada ao usuário e a resposta fica registrada no perfil antes de qualquer currículo. O texto da vaga é salvo uma vez e reaproveitado pelo número da última busca. O avaliador, separado de quem escreve, também aponta afirmações sem respaldo, e a entrega só sai de uma versão limpa. O ciclo para cedo quando o que falta são fatos. O anti-invenção passa a ler só as seções de fatos, cobre o que faltava e reconhece o vocabulário em inglês. O PDF avisa problemas de layout e imprime o que faltava. Preferências ficam no perfil. Um pre-commit roda todos os testes.

## User Stories

### Entrevista de lacunas

1. Como usuário, quero que a triagem me pergunte, para cada lacuna, "já fez? onde? o quê?", para os fatos verdadeiros entrarem no perfil antes do currículo.
2. Como usuário, quero responder se é experiência profissional, projeto pessoal ou só conhecimento, para o currículo não promover um estudo a experiência.
3. Como usuário, quero que cada resposta seja gravada com data e origem "informado pelo usuário", para saber depois de onde veio o fato.
4. Como usuário, quero que um "não tenho" também fique registrado, para não ser perguntado de novo na próxima vaga.
5. Como usuário, quero poder deixar uma lacuna como "não respondida", para não travar quando não sei responder agora.
6. Como usuário, quero que a saída da triagem separe "não tenho" de "não está registrado", para saber o que ainda posso completar.
7. Como usuário, quero que a saída separe requisito obrigatório de diferencial, para decidir se vale a pena a candidatura.
8. Como usuário, quero que o `/curriculo` não rode enquanto houver lacuna sem resposta nem marcação de "não respondida", para não descobrir fatos no meio da geração.
9. Como usuário, quero que a gravação no perfil preserve o fim de linha de cada trecho (CRLF e LF convivem), para o arquivo não virar um diff inteiro.
10. Como usuário, quero que nada fora do ponto de inserção mude no perfil, para confiar que a gravação não apaga fatos.

### Texto da vaga

11. Como usuário, quero colar o texto de uma vaga uma única vez, para não repetir isso no `/curriculo`.
12. Como usuário, quero rodar `/triagem N` com o número da última busca, para não copiar link.
13. Como usuário, quero rodar `/curriculo N` numa sessão nova e reaproveitar o texto salvo, para continuar de onde parei.
14. Como usuário, quero uma mensagem clara quando o número não existe na última busca, para não gerar currículo para a vaga errada.
15. Como usuário, quero que o sistema peça o texto só quando a vaga nunca foi salva e o link não abre.
16. Como usuário, quero que o texto salvo fique em `private/vagas/`, para não sair da área privada.

### Checagem semântica

17. Como usuário, quero que quem avalia, e não escreveu, aponte frases sem respaldo com o motivo, para a checagem não ser autoavaliação.
18. Como usuário, quero que métrica atribuída ao escopo errado e resultado atribuído à causa errada sejam tratados como sem respaldo.
19. Como usuário, quero que uma versão com afirmação sem respaldo nunca seja entregue.
20. Como usuário, quero que o ciclo tente corrigir uma versão com problema, mesmo que a nota já tenha atingido o alvo.
21. Como usuário, quero que, havendo versões limpas, a de melhor nota entre elas seja entregue, para uma versão antiga com problema não travar a entrega.
22. Como usuário, quero que a entrega falhe com a lista de frases e motivos quando nenhuma versão está limpa.

### Anti-invenção

23. Como usuário, quero que a descrição de cada projeto seja checada, para não haver texto livre fora da verificação.
24. Como usuário, quero que "Integrations", "Solutions", "Data structures", "Algorithms", "Unit testing", "Integration testing", "System integration" e "In Progress" passem quando o equivalente em português consta no perfil.
25. Como usuário, quero que os mesmos termos continuem reprovados quando o equivalente não consta.
26. Como usuário, quero que o que está em "Lacunas conhecidas", "Não Incluir", "Termos proibidos", "Certificações expiradas" e "Preferências de currículo" não conte como fato.
27. Como usuário, quero que telefone e links do currículo sejam conferidos contra o contato do perfil, para não sair um número ou endereço errado.

### Ciclo de revisão

28. Como usuário, quero que o avaliador separe lacunas de fato de problemas de redação, para o sistema saber se revisar adianta.
29. Como usuário, quero que o ciclo pare quando só restam lacunas de fato, para não gastar cota.
30. Como usuário, quero ver no relatório o motivo da parada.
31. Como usuário, quero um comando para reiniciar o ciclo quando entram fatos novos, guardando as versões anteriores.
32. Como usuário, quero que o Guardrail 8 descreva a regra nova.

### PDF

33. Como usuário, quero ser avisado quando o PDF passar de 1 página.
34. Como usuário, quero ser avisado quando algo estourar a margem (`Overfull` no log).
35. Como usuário, quero o LinkedIn impresso no cabeçalho, além do portfólio.
36. Como usuário, quero cada projeto separado, mesmo sem destaques, com a sua URL.
37. Como usuário, quero que palavras continuem sem hifenização, para a leitura por ATS.

### Preferências

38. Como usuário, quero uma seção "Preferências de currículo" no perfil, lida pelo `/curriculo`, para não repetir as mesmas instruções.
39. Como usuário, quero que as preferências dadas estejam nela: 1 página; competências por categoria; telefone com código do país; portfólio e GitHub no cabeçalho; não usar o cargo-alvo como cargo atual; resumo com escala e interesse, sem afirmar experiência não comprovada.

### Manutenção

40. Como mantenedor, quero um alvo do `make` que rode todos os testes e mostre qual falhou.
41. Como mantenedor, quero um pre-commit versionado que rode esse alvo, ativado pelo `make setup`.
42. Como usuário, quero que a gravação da rodada aceite `requisitos` em lista, que é o formato que a leitura do LinkedIn devolve.

## Implementation Decisions

### Base de fatos do perfil

- A checagem de fatos ignora as seções "Lacunas conhecidas", "Não Incluir", "Termos proibidos", "Certificações expiradas (não incluir em currículos)", "Preferências de currículo" e "Regras de comunicação". Títulos são comparados normalizados (acento, caixa), e a seção vai até o próximo título de mesmo nível.
- A checagem de termos proibidos continua lendo a sua própria seção.
- Seções novas que não sejam de fatos precisam entrar nessa lista; registre isso no modelo do perfil.

### Entrevista de lacunas

- Cada lacuna na saída da triagem traz o requisito, o tipo (obrigatório ou diferencial) e a situação: "não tenho", "não está registrado" ou "não respondida". "Não está registrado" é o estado antes da pergunta.
- A validação da saída de triagem recusa lacuna sem tipo ou situação. Continua aceita a declaração explícita de que não há lacunas.
- A gravação da resposta no perfil é um subcomando de script, não edição livre pelo modelo. Tipos de resposta: experiência profissional, projeto pessoal, conhecimento, não tenho.
- Respostas positivas entram na seção de adendos, com data, tipo, onde, o quê e a origem "informado pelo usuário". "Não tenho" entra em "Lacunas conhecidas", fora da base de fatos.
- Lacuna que já está em "Lacunas conhecidas" aparece como "não tenho" sem nova pergunta.
- O gate do `/curriculo` é uma checagem de script sobre a triagem salva da vaga: falha se houver lacuna "não está registrado". Vaga sem triagem salva: o `/curriculo` faz a triagem primeiro.
- A tela Vagas da UI roda a triagem sem interação (`claude -p`). Nesse modo não há perguntas: a triagem é salva com "não está registrado", e o `/curriculo` faz a entrevista antes de passar pelo gate.
- Os fatos citados como resposta vêm só do usuário; o modelo não completa "onde" nem "o quê".

### Texto da vaga

- A triagem grava a descrição em `private/vagas/`, associada à vaga por uma chave estável (o link normalizado; sem link, empresa e cargo).
- Um subcomando resolve a entrada: número da última busca, link ou texto. Para número, devolve o link e, se existir, o caminho do texto salvo. `/triagem` e `/curriculo` usam o mesmo subcomando.
- Número sem arquivo de busca ou fora da lista é erro com mensagem.

### Avaliador

- O JSON do avaliador passa a ter `nota`, `pontos_fortes`, `palavras_chave`, `lacunas_de_fato`, `problemas_de_redacao` e `sem_respaldo` (itens com frase e motivo). `lacunas_de_fato` substitui `lacunas`; todos são obrigatórios.
- Regra de decisão, valendo a primeira que se aplicar:
  1. Atingiu o teto de revisões: parar.
  2. A última versão tem `sem_respaldo`: revisar.
  3. A nota atingiu o alvo: parar.
  4. Há `lacunas_de_fato` e nenhum `problemas_de_redacao`: parar (qualquer avaliação, não só a primeira).
  5. A nota não melhorou: parar.
  6. Nos demais casos: revisar.
- A finalização escolhe a melhor nota entre as versões com `sem_respaldo` vazio (empate: a mais antiga). Sem nenhuma, falha, lista frases e motivos e não copia currículo.
- Para revisar, quem escreve recebe `pontos_fortes`, `palavras_chave`, `problemas_de_redacao` e `sem_respaldo`; nunca `lacunas_de_fato`.
- Um subcomando de reinício arquiva as versões atuais numa pasta numerada, sem apagar nada.
- A releitura por quem escreveu deixa de ser a única camada semântica: as instruções do `/curriculo` dizem que a palavra final é do avaliador.

### Guardrail 8 (aprovado pelo usuário)

> 8. Ciclo de revisão: avaliador separado de quem escreve; nota-alvo 8.5; máximo 3 revisões; parar se não melhorar ou se o que falta para o alvo forem só lacunas de fato; entregar a de melhor nota entre as versões sem afirmação sem respaldo (se não houver nenhuma, não entregar).

### Anti-invenção

- A descrição de projeto entra como texto livre.
- O glossário EN→PT ganha os termos da história 24, mantendo a regra de que o equivalente em português precisa constar na base de fatos.
- "Solutions" em título é declaração de posicionamento: trate como tradução comum (exige o equivalente no perfil), sem exceção nem afrouxamento.
- Telefone é comparado só pelos dígitos; links, sem protocolo, `www` e barra final. Valor ausente do contato do perfil bloqueia a entrega.

### PDF

- Contagem de páginas e `Overfull` vêm do log da compilação. São avisos: o PDF é gerado e o comando sai com sucesso. O `/curriculo` mostra os avisos na entrega e tenta voltar para 1 página.
- LinkedIn no cabeçalho, separação de projetos sem destaques e URL de projeto são ajustes feitos sobre o `.tex` gerado, porque `vendor/` não é versionado. O ajuste passa a receber os dados do `resume.json`.
- A mudança de hifenização que está sem commit faz parte desta entrega e ganha teste.

### Preferências

- A seção é criada no perfil real e no modelo de perfil. As instruções do `/curriculo` a leem como regras de forma, nunca como fatos.

### Testes automáticos e rodada

- Um alvo do `make` roda todos os testes (Python e shell). O pre-commit fica numa pasta versionada de hooks, ativada pelo `make setup`. Sem CI.
- A validação das vagas aceita `requisitos` como texto ou lista de textos e junta a lista numa linha; outros tipos são recusados com mensagem.

### Ordem sugerida

1. Testes automáticos e pre-commit.
2. Base de fatos e demais itens do anti-invenção.
3. Avaliador (`sem_respaldo`, parada, reinício, Guardrail 8).
4. Texto da vaga e entrevista de lacunas.
5. Preferências e PDF.
6. Correção de `requisitos` em lista.

## Testing Decisions

- Um bom teste observa o comportamento externo: entrada, saída, código de saída e arquivos gravados. Não testa funções auxiliares.
- Os pontos de teste são os que já existem: linha de comando e funções públicas dos scripts de triagem, avaliador, anti-invenção, currículo e busca. Nenhuma camada nova.
- Só dados fictícios em diretório temporário; sem rede, sem `private/` real, sem `vendor/` real.
- O PDF é testado com o gerador e o `pdflatex` falsos já usados nos testes de currículo, com o falso escrevendo um log com número de páginas e `Overfull`.
- Casos obrigatórios:
  - finalização falhando com `sem_respaldo` não vazio em todas as versões, e escolhendo a limpa quando existe;
  - cada regra de decisão, inclusive a ordem entre elas;
  - descrição de projeto com fato inventado é reprovada;
  - cada termo novo do glossário, nos casos positivo e negativo;
  - termo presente só em seção que não é de fatos é reprovado;
  - gravação de resposta em perfil com CRLF e LF misturados altera só o trecho inserido;
  - número da última busca resolvido numa execução separada, reaproveitando o texto salvo;
  - `requisitos` em lista gravado sem erro.
- Referência: os testes atuais do avaliador (pasta temporária com versões fictícias), do currículo (falsos injetados por `vendor` e `PATH`) e da triagem (fixtures de configuração).
- As instruções dos comandos não têm teste automático; por isso, o que é obrigatório vira checagem de script.

## Out of Scope

- CI.
- Alterar `vendor/`.
- Refazer o currículo da candidatura já enviada.
- Enviar candidaturas ou preencher formulários.
- Verificação semântica automática por script.
- Telas da UI, salvo ajuste para não quebrar com o novo formato da avaliação ou da triagem.

## Further Notes

- Pastas de currículo antigas têm avaliações no formato anterior. Elas continuam legíveis na UI; só o ciclo novo exige os campos novos.
- As preferências de currículo vieram de um arquivo de recomendações entregue pelo usuário (na pasta de downloads do Windows) e estão resumidas na história 39.
- Commit e push só quando o usuário pedir; em `main`, criar um branch antes.
