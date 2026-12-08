---
description: Triagem de uma vaga (link ou texto colado) contra o perfil
argument-hint: <número da última busca, link ou texto da vaga>
---
Triagem da vaga: $ARGUMENTS

`--sem-perguntas` nos argumentos (tela Vagas da UI, `claude -p`): é um modo sem interação. Tire a flag antes do passo 2 e pule o passo 8; as lacunas ficam "não está registrado" e o `/curriculo` faz a entrevista depois.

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
5. **Regras de conteúdo.** Só cite fatos do usuário que estejam em `profile_truth.md`. Nunca invente métricas, tecnologias, cargos, certificações ou datas. Tudo que a vaga exige ou pede como diferencial e não consta no perfil vai em **Lacunas**. O que está em "Lacunas conhecidas", "Não Incluir" ou "Certificações expiradas" não é fato. Nenhuma consulta externa com dados pessoais.
6. **Formato da saída** (markdown):
   ```
   # Triagem: <Empresa>, <Cargo>
   Nota de aderência: N/10
   ## Motivos
   - ...
   ## Lacunas
   - <requisito> | obrigatório | não está registrado
   - <requisito> | diferencial | não tenho
   ```
   Uma lacuna por linha, sempre com requisito, tipo (`obrigatório` ou `diferencial`) e situação: `não tenho` (já consta em "Lacunas conhecidas" do perfil, mesmo com outras palavras), `não está registrado` (ainda não perguntado) ou `não respondida`. Use no requisito o nome curto da tecnologia ou competência. Sem lacunas, escreva só "Nenhuma lacuna identificada.".
7. **Salvar.** Grave a saída num arquivo temporário e o texto completo da vaga (o que você leu ou o que o usuário colou, sem resumir) em outro, e rode `python3 scripts/triagem.py salvar <arquivo> --empresa "<Empresa>" --cargo "<Cargo>" --descricao <arquivo-do-texto> --link "<link>"` (sem `--link` se não há link). Com `numero`, use `empresa` e `cargo` devolvidos no passo 2. O texto da vaga fica em `private/vagas/descricoes/` e é reaproveitado depois. O arquivo vai para `private/vagas/`. Se o validador reclamar, corrija a saída e repita. Mostre a triagem e o caminho ao usuário.
8. **Entrevista de lacunas.** Para cada lacuna `não está registrado`, pergunte ao usuário: já fez? onde? o quê? E se foi experiência profissional, projeto pessoal ou só conhecimento. Pode perguntar várias de uma vez. Grave cada resposta com o script (nunca edite o perfil à mão):
   `python3 scripts/triagem.py responder --triagem <arquivo da triagem> --requisito "<requisito>" --resposta experiencia|projeto|conhecimento|nao-tenho|nao-respondida [--onde "..."] [--oque "..."]`
   - `--onde` e `--oque` são **só o que o usuário disse**, com as palavras dele: não complete, não deduza, não melhore. Se faltar "onde" ou "o quê", pergunte; se a resposta não citar o nome da tecnologia, peça que ele a cite.
   - Ele não sabe ou não quer responder agora: `nao-respondida`.
   Ao final, mostre a triagem atualizada.

Não envie nada em nome do usuário.
