#!/usr/bin/env bash
# Roda todos os testes (tests/test_*.py e tests/test_*.sh) e diz quais falharam.
cd "$(dirname "$0")/.." || exit 1
FALHAS=()
rodar() { # arquivo, comando...
  local arq="$1" saida; shift
  echo "== $arq"
  if ! saida="$("$@" 2>&1)"; then
    printf '%s\n' "$saida"
    FALHAS+=("$arq")
  fi
}
for t in tests/test_*.py; do
  [ -e "$t" ] || continue
  m="${t%.py}"; rodar "$t" python3 -m unittest "${m//\//.}"
done
for t in tests/test_*.sh; do
  [ -e "$t" ] && rodar "$t" bash "$t"
done
if [ ${#FALHAS[@]} -eq 0 ]; then echo "TODOS OS TESTES PASSARAM"; exit 0; fi
for f in "${FALHAS[@]}"; do echo "FALHOU: $f"; done
exit 1
