---
description: Triagem de uma vaga (link ou texto colado) contra o perfil
argument-hint: <número da última busca, link ou texto da vaga>
---
Triagem da vaga: $ARGUMENTS

Siga os Guardrails do `CLAUDE.md`. Passos, nesta ordem:

1. **Gate.** Rode `python3 scripts/triagem.py check`. Se sair com erro, mostre as mensagens, diga para preencher `busca.yaml`/`vagas_excluidas.md` (ver `busca.example.yaml`) e PARE. Não faça mais nada.
2. **Entrada.** Rode `python3 scripts/triagem.py entrada "<argumentos>"` (JSON: `tipo`, `link`, `empresa`, `cargo`, `texto_salvo`). Se sair com erro (número sem busca ou fora da lista), mostre a mensagem e PARE.
   - `vazio`: peça o número, o link ou o texto da vaga e pare.
   - `texto_salvo` preenchido: leia esse arquivo e use-o como texto da vaga; não abra o link nem peça o texto.
   - Sem texto salvo e com `link` (tipo `link` ou `numero`):
     - vaga do Rebase (`Atribuição` do Rebase ou link `rebasedev.com.br/jobs/…`): leia primeiro a página markdown pública `<url>.md` com WebFetch (sem token). Se ela falhar, tente o link do ATS com WebFetch. Se os dois falharem, peça ao usuário que cole o texto da vaga e PARE. Se a página disser que a vaga foi encerrada, abra a triagem com um aviso em destaque no topo (ex.: `> **ATENÇÃO: vaga encerrada segundo o Rebase.**`) e siga normalmente, sem parar.
     - outra origem: tente abrir com WebFetch. Se não abrir ou vier sem descrição útil, peça ao usuário que cole o texto da vaga e PARE. Não procure a vaga em outro site nem via WebSearch. Quando o usuário colar o texto, continue a triagem e mantenha o `link` no passo de salvar.
   - `texto`: use como está.
3. **Contexto (apenas leitura).** Leia `private/perfil/profile_truth.md`, `busca.yaml` e `private/perfil/vagas_excluidas.md`. Se a vaga/empresa constar em `vagas_excluidas.md` ou bater com um `deal_breakers`, diga isso com destaque.
4. **Prompt do upstream.** Leia `vendor/meu-emprego-novo/meu-emprego-novo-pipeline/prompts/03-triagem.md` (se faltar, avise para rodar `make setup`) e aplique-o à vaga, com os três arquivos acima.
5. **Regras de conteúdo.** Só cite fatos do usuário que estejam em `profile_truth.md`. Nunca invente métricas, tecnologias, cargos, certificações ou datas. Tudo que a vaga exige e não consta no perfil vai em **Lacunas**. Nenhuma consulta externa com dados pessoais.
6. **Formato da saída** (markdown):
   ```
   # Triagem: <Empresa>, <Cargo>
   Nota de aderência: N/10
   ## Motivos
   - ...
   ## Lacunas
   - ... (ou "Nenhuma lacuna identificada.")
   ```
7. **Salvar.** Grave a saída num arquivo temporário e o texto completo da vaga (o que você leu ou o que o usuário colou, sem resumir) em outro, e rode `python3 scripts/triagem.py salvar <arquivo> --empresa "<Empresa>" --cargo "<Cargo>" --descricao <arquivo-do-texto> --link "<link>"` (sem `--link` se não há link). Com `numero`, use `empresa` e `cargo` devolvidos no passo 2. O texto da vaga fica em `private/vagas/descricoes/` e é reaproveitado depois. O arquivo vai para `private/vagas/`. Se o validador reclamar, corrija a saída e repita. Mostre a triagem e o caminho ao usuário.

Não envie nada em nome do usuário.
