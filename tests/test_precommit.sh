#!/usr/bin/env bash
# Testes do alvo `make test` e do pre-commit versionado, num repositório temporário
# com testes falsos (assim não há recursão para a suíte real).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FAILS=0
ok()   { echo "ok   - $1"; }
fail() { echo "FAIL - $1"; FAILS=$((FAILS+1)); }
check() { local d="$1"; shift; if "$@" >/dev/null 2>&1; then ok "$d"; else fail "$d"; fi; }

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
PROJ="$TMP/proj"; mkdir -p "$PROJ/tests" "$PROJ/scripts"
cp "$ROOT/Makefile" "$PROJ/"
cp "$ROOT/scripts/testar.sh" "$PROJ/scripts/"
cp -r "$ROOT/.githooks" "$PROJ/"
git -C "$PROJ" init -q
git -C "$PROJ" config user.name t
git -C "$PROJ" config user.email t@t
git -C "$PROJ" config core.hooksPath .githooks
: > "$PROJ/tests/__init__.py"

teste_py() { # nome, asserção
  printf 'import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertTrue(%s)\n' "$2" \
    > "$PROJ/tests/$1.py"
}
printf 'exit 0\n' > "$PROJ/tests/test_shell.sh"
teste_py test_bom True
git -C "$PROJ" add -A

OUT="$(git -C "$PROJ" commit -qm ok 2>&1)"; RC=$?
check "commit com testes passando é aceito" test $RC -eq 0

teste_py test_quebrado False
git -C "$PROJ" add -A
OUT="$(git -C "$PROJ" commit -qm quebrado 2>&1)"; RC=$?
check "commit com teste Python quebrado é barrado" test $RC -ne 0
check "a saída diz qual teste Python falhou" grep -q "FALHOU: tests/test_quebrado.py" <<<"$OUT"

teste_py test_quebrado True
printf 'echo detalhe-do-shell; exit 3\n' > "$PROJ/tests/test_shell.sh"
OUT="$(cd "$PROJ" && make test 2>&1)"; RC=$?
check "make test sai com erro quando um teste shell falha" test $RC -ne 0
check "a saída diz qual teste shell falhou" grep -q "FALHOU: tests/test_shell.sh" <<<"$OUT"
check "a saída mostra o detalhe da falha" grep -q "detalhe-do-shell" <<<"$OUT"

if [ $FAILS -eq 0 ]; then echo "TODOS OK"; else echo "$FAILS falha(s)"; exit 1; fi
