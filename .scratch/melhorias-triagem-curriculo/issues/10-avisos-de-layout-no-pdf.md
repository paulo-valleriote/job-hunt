# 10: Avisos de layout no PDF

**What to build:** A geração do PDF avisa quando ele passa de 1 página ou quando algo estoura a margem. Inclui o ajuste que desliga a hifenização, que está sem commit na árvore de trabalho.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

Spec: `../spec.md`. Só dados fictícios em testes; nada de `private/` em commits.

- [ ] Aviso quando o log da compilação indica mais de 1 página
- [ ] Aviso quando o log tem `Overfull`
- [ ] Avisos não bloqueiam: o PDF é gerado e o comando sai com sucesso
- [ ] O `/curriculo` mostra os avisos na entrega e tenta voltar para 1 página
- [ ] Há teste da hifenização desligada
- [ ] Testes usam gerador e `pdflatex` falsos
