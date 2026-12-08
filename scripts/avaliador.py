#!/usr/bin/env python3
"""Ciclo avaliador/revisão do /curriculo (Guardrail 8).

Layout na pasta do currículo: versoes/vN/{resume.json,avaliacao.json}.

  avaliador.py validar <avaliacao.json>   -> valida o JSON do avaliador
  avaliador.py decidir <pasta> [--max-revisoes N] -> imprime 'revisar' ou 'parar: <motivo>'
  avaliador.py feedback <pasta>           -> o que quem revisa recebe da última avaliação (sem lacunas de fato)
  avaliador.py finalizar <pasta>          -> copia a de melhor nota entre as versões sem afirmação sem
                                             respaldo p/ resume.json e grava rating_report.md
  avaliador.py reiniciar <pasta>          -> arquiva o ciclo em anteriores/ciclo-N (entraram fatos novos)

O teto de revisões (padrão 3) vem de --max-revisoes ou da variável JOBHUNT_MAX_REVISOES.
"""
import argparse, json, os, re, shutil, sys
from pathlib import Path

ALVO = 8.5
MAX_REV = 3
LISTAS = ("pontos_fortes", "palavras_chave", "lacunas_de_fato", "problemas_de_redacao", "sem_respaldo")
CAMPOS = ("nota", *LISTAS)
PARA_QUEM_REVISA = ("pontos_fortes", "palavras_chave", "problemas_de_redacao", "sem_respaldo")


def validar_avaliacao(d):
    if not isinstance(d, dict):
        return ["a avaliação deve ser um objeto JSON"]
    erros = [f"campo ausente: {c}" for c in CAMPOS if c not in d]
    n = d.get("nota")
    if "nota" in d and (isinstance(n, bool) or not isinstance(n, (int, float)) or not 1 <= n <= 10):
        erros.append("nota deve ser número de 1 a 10")
    erros += [f"{c} deve ser lista" for c in LISTAS if c in d and not isinstance(d[c], list)]
    if isinstance(d.get("sem_respaldo"), list):
        for x in d["sem_respaldo"]:
            if not (isinstance(x, dict) and all(str(x.get(k) or "").strip() for k in ("frase", "motivo"))):
                erros.append("cada item de sem_respaldo precisa de 'frase' e 'motivo'")
                break
    return erros


def decidir(avaliacoes, alvo=ALVO, max_rev=MAX_REV):
    """avaliacoes: a de cada versão, em ordem. Retorna ('revisar'|'parar', motivo); vale a primeira regra."""
    ultima, notas = avaliacoes[-1], [x["nota"] for x in avaliacoes]
    if len(notas) - 1 >= max_rev:
        return "parar", f"máximo de {max_rev} revisões atingido"
    if ultima["sem_respaldo"]:
        return "revisar", ""
    if notas[-1] >= alvo:
        return "parar", f"nota-alvo {alvo} atingida"
    if ultima["lacunas_de_fato"] and not ultima["problemas_de_redacao"]:
        return "parar", "só restam lacunas de fato, que revisão não cobre"
    if len(notas) > 1 and notas[-1] <= max(notas[:-1]):
        return "parar", "a última revisão não melhorou a nota"
    return "revisar", ""


def _teto(arg=None):
    return arg if arg is not None else int(os.environ.get("JOBHUNT_MAX_REVISOES", MAX_REV))


def _versoes(pasta):
    dirs = sorted((p for p in (Path(pasta) / "versoes").glob("v*") if re.fullmatch(r"v\d+", p.name)),
                  key=lambda p: int(p.name[1:]))
    return [(int(p.name[1:]), p, json.loads((p / "avaliacao.json").read_text(encoding="utf-8")))
            for p in dirs if (p / "avaliacao.json").is_file()]


def _avaliadas(pasta):
    vs = _versoes(pasta)
    if not vs:
        raise ValueError("nenhuma versão avaliada em versoes/")
    for n, _, av in vs:
        erros = validar_avaliacao(av)
        if erros:
            raise ValueError(f"v{n}/avaliacao.json inválida ({'; '.join(erros)}). Se é de um ciclo no formato "
                             "anterior, rode 'avaliador.py reiniciar <pasta>'")
    return vs, [v[2] for v in vs]


def _relatorio(vs, fim):
    linhas = ["# Rating report", "", "## Histórico de notas", "",
              "| Versão | Nota | Sem respaldo |", "|---|---|---|"]
    linhas += [f"| v{k} | {a['nota']} | {len(a['sem_respaldo'])} |" for k, _, a in vs]
    return "\n".join(linhas + [""] + fim + [""])


def _itens(lista):
    return [f"- {x}" for x in lista] or ["- nenhum"]


def finalizar(pasta, max_rev=None):
    pasta = Path(pasta)
    vs, avaliacoes = _avaliadas(pasta)
    acao, motivo = decidir(avaliacoes, max_rev=_teto(max_rev))
    if acao == "revisar":
        motivo = "ciclo interrompido antes de uma condição de parada"
    limpas = [i for i, a in enumerate(avaliacoes) if not a["sem_respaldo"]]
    if not limpas:
        frases = [f"- v{k}: \"{x['frase']}\": {x['motivo']}" for k, _, a in vs for x in a["sem_respaldo"]]
        (pasta / "rating_report.md").write_text(_relatorio(vs, [
            f"Motivo da parada: {motivo}", "Entregue: nenhuma (todas têm afirmação sem respaldo)", "",
            "## Sem respaldo", ""] + frases), encoding="utf-8")
        # o PDF na pasta é de uma versão reprovada (a UI o ofereceria); versoes/ guarda o resume.json de cada uma
        (pasta / "curriculo.pdf").unlink(missing_ok=True)
        raise ValueError("nenhuma versão sem afirmação sem respaldo; nada foi entregue:\n" + "\n".join(frases))
    melhor = max(limpas, key=lambda i: (avaliacoes[i]["nota"], -i))  # empate: a mais antiga
    n, dirv, av = vs[melhor]
    shutil.copyfile(dirv / "resume.json", pasta / "resume.json")
    fim = [f"Motivo da parada: {motivo}", f"Entregue: v{n} (nota {av['nota']})", "",
           f"## Avaliação da versão entregue (v{n})", "", "Pontos fortes:"] + _itens(av["pontos_fortes"])
    fim += ["", "Lacunas de fato:"] + _itens(av["lacunas_de_fato"])
    fim += ["", "Problemas de redação:"] + _itens(av["problemas_de_redacao"])
    fim += ["", "Palavras-chave: " + ", ".join(av["palavras_chave"])]
    (pasta / "rating_report.md").write_text(_relatorio(vs, fim), encoding="utf-8")
    return n


def feedback(pasta):
    """O que quem revisa recebe: nunca as lacunas de fato."""
    ultima = _avaliadas(pasta)[1][-1]
    return {c: ultima[c] for c in PARA_QUEM_REVISA}


def reiniciar(pasta):
    """Move versoes/ e rating_report.md para anteriores/ciclo-N (com cópia do resume.json e do PDF atuais)."""
    pasta = Path(pasta)
    if not (pasta / "versoes").is_dir():
        raise ValueError("não há versoes/ para arquivar")
    n = 1
    while (pasta / "anteriores" / f"ciclo-{n}").exists():
        n += 1
    destino = pasta / "anteriores" / f"ciclo-{n}"
    destino.mkdir(parents=True)
    for nome in ("resume.json", "curriculo.pdf"):
        if (pasta / nome).is_file():
            shutil.copy2(pasta / nome, destino / nome)
    for nome in ("versoes", "rating_report.md"):
        if (pasta / nome).exists():
            (pasta / nome).rename(destino / nome)
    return destino


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validar").add_argument("arquivo")
    for nome in ("feedback", "reiniciar"):
        sub.add_parser(nome).add_argument("pasta")
    for nome in ("decidir", "finalizar"):
        s = sub.add_parser(nome); s.add_argument("pasta"); s.add_argument("--max-revisoes", type=int)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "validar":
            erros = validar_avaliacao(json.loads(Path(a.arquivo).read_text(encoding="utf-8")))
            for e in erros:
                print("ERRO:", e, file=sys.stderr)
            return 1 if erros else 0
        if a.cmd == "decidir":
            acao, motivo = decidir(_avaliadas(a.pasta)[1], max_rev=_teto(a.max_revisoes))
            print(f"{acao}: {motivo}" if motivo else acao)
        elif a.cmd == "feedback":
            print(json.dumps(feedback(a.pasta), ensure_ascii=False, indent=1))
        elif a.cmd == "reiniciar":
            print(f"ciclo anterior arquivado em {reiniciar(a.pasta)}")
        else:
            print(f"entregue: v{finalizar(a.pasta, a.max_revisoes)}")
    except (ValueError, OSError, json.JSONDecodeError, KeyError) as e:
        print("ERRO:", e, file=sys.stderr); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
