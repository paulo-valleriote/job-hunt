#!/usr/bin/env python3
"""Apoio ao comando /triagem: gate, classificação da entrada, validação e gravação.

  triagem.py check [--busca ..] [--excluidas ..] [--perfil ..]
  triagem.py entrada <número|link|texto> [--vagas private/vagas]
      resolve a entrada do /triagem e do /curriculo; imprime JSON
      {tipo: numero|link|texto|vazio, link, empresa, cargo, texto_salvo}
  triagem.py salvar <arquivo> --empresa E --cargo C --descricao <texto da vaga> [--link L]
      [--vagas private/vagas] [--data AAAA-MM-DD]
"""
import argparse, hashlib, json, re, sys, unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validar_config  # noqa: E402

PERFIL = ROOT / "private/perfil/profile_truth.md"
VAGAS = ROOT / "private/vagas"
URL_RE = re.compile(r"^https?://\S+$")
NOTA_RE = re.compile(r"Nota de aderência:\s*(\d+(?:[.,]\d+)?)\s*/\s*10", re.I)


def preflight(busca, excluidas, perfil):
    probs = validar_config.validate(busca, excluidas)
    if not Path(perfil).is_file():
        probs.append(validar_config.Problem(Path(perfil), 0, "profile_truth.md não encontrado (rode make setup)"))
    return probs


def classificar_entrada(arg):
    s = arg.strip()
    if not s:
        return "vazio"
    if s.isdigit():
        return "numero"
    return "link" if URL_RE.match(s) else "texto"


def _slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def caminho_triagem(vagas, data, empresa, cargo):
    return Path(vagas) / f"{data}-triagem-{_slug(empresa)}-{_slug(cargo)}.md"


RASTREIO = ("utm_", "trk", "refid", "trackingid", "gclid", "fbclid", "lipi")


def chave_link(link):
    """Link normalizado: sem protocolo, www, barra final e parâmetros de rastreio (os demais parâmetros
    ficam: em muitos sites é neles que está o id da vaga). No LinkedIn vale só o id."""
    m = re.search(r"linkedin\.com/jobs/(?:view/(?:[^/?#]*-)?|[^#]*[?&]currentJobId=)(\d{6,})", link, re.I)
    if m:
        return f"linkedin:{m[1]}"
    u = urlsplit(link.strip())
    consulta = urlencode(sorted((k, v) for k, v in parse_qsl(u.query)
                                if not k.lower().startswith(RASTREIO)))
    chave = re.sub(r"^www\.", "", u.netloc.lower()) + u.path.rstrip("/")
    return f"{chave}?{consulta}" if consulta else chave


def caminho_descricao(vagas, link="", empresa="", cargo=""):
    """Onde fica o texto da vaga: chave pelo link; sem link, por empresa e cargo."""
    if link:
        k = chave_link(link)
        nome = f"{_slug(k)[:60]}-{hashlib.sha1(k.encode()).hexdigest()[:8]}"
    else:
        nome = f"{_slug(empresa)}-{_slug(cargo)}"
    return Path(vagas) / "descricoes" / f"{nome}.md"


def ultima_busca(vagas_dir=VAGAS):
    """Vagas do arquivo de busca mais recente, com o número impresso nele; None se não há busca."""
    arqs = sorted(Path(vagas_dir).glob("*-busca.md"))
    if not arqs:
        return None
    arq = arqs[-1]
    partes = re.split(r"^##\s+(\d+)\.[ \t]*", arq.read_text(encoding="utf-8"), flags=re.M)
    vagas = []
    for numero, bloco in zip(partes[1::2], partes[2::2]):
        titulo, _, resto = bloco.partition("\n")
        v = {"numero": int(numero), "titulo": titulo.strip()}
        for chave in ("empresa", "link", "data", "trecho"):
            m = re.search(rf"^- {chave}:[ \t]*(.*)$", resto, re.M | re.I)
            v[chave] = m.group(1).strip() if m else ""
        vagas.append(v)
    return {"arquivo": arq, "data": arq.name[:10], "vagas": vagas}


def resolver(entrada, vagas_dir=VAGAS):
    """Número da última busca, link ou texto -> dados da vaga e o texto salvo, se houver."""
    tipo = classificar_entrada(entrada)
    r = {"tipo": tipo, "link": "", "empresa": "", "cargo": "", "texto_salvo": None}
    if tipo == "link":
        r["link"] = entrada.strip()
    elif tipo == "numero":
        busca = ultima_busca(vagas_dir)
        if not busca:
            raise ValueError("não há arquivo de busca; rode /busca ou passe o link ou o texto da vaga")
        v = next((v for v in busca["vagas"] if v["numero"] == int(entrada)), None)
        if not v:
            raise ValueError(f"a vaga {entrada.strip()} não existe em {busca['arquivo'].name} "
                             f"({len(busca['vagas'])} vaga(s))")
        r.update(link=v["link"], empresa=v["empresa"], cargo=v["titulo"])
    if r["link"] or r["empresa"]:
        chaves = [caminho_descricao(vagas_dir, link=r["link"])] if r["link"] else []
        if r["empresa"]:
            chaves.append(caminho_descricao(vagas_dir, empresa=r["empresa"], cargo=r["cargo"]))
        r["texto_salvo"] = next((str(p) for p in chaves if p.is_file()), None)
    return r


def _secao(texto, nome):
    m = re.search(rf"^##\s+{nome}\s*$(.*?)(?=^##\s|\Z)", texto, re.M | re.S | re.I)
    return m.group(1).strip() if m else None


def validar_saida(texto):
    erros = []
    m = NOTA_RE.search(texto)
    if not m:
        erros.append('falta "Nota de aderência: N/10"')
    elif not 0 <= float(m.group(1).replace(",", ".")) <= 10:
        erros.append("nota de aderência fora de 0 a 10")
    for nome in ("Motivos", "Lacunas"):
        c = _secao(texto, nome)
        if c is None:
            erros.append(f"falta a seção '## {nome}'")
        elif not c:
            erros.append(f"seção '## {nome}' vazia (se não há lacunas, diga explicitamente)")
    return erros


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--busca", default=str(ROOT / "busca.yaml"))
    c.add_argument("--excluidas", default=str(ROOT / "private/perfil/vagas_excluidas.md"))
    c.add_argument("--perfil", default=str(PERFIL))
    e = sub.add_parser("entrada")
    e.add_argument("texto")
    e.add_argument("--vagas", default=str(VAGAS))
    s = sub.add_parser("salvar")
    s.add_argument("arquivo")
    s.add_argument("--empresa", required=True)
    s.add_argument("--cargo", required=True)
    s.add_argument("--descricao", required=True, help="arquivo com o texto da vaga")
    s.add_argument("--link", default="")
    s.add_argument("--vagas", default=str(VAGAS))
    s.add_argument("--data", default=date.today().isoformat())
    a = ap.parse_args(argv)

    if a.cmd == "check":
        probs = preflight(a.busca, a.excluidas, a.perfil)
        for p in probs:
            print(p, file=sys.stderr)
        if probs:
            print(f"Configuração incompleta ({len(probs)} problema(s)). /triagem não vai rodar.", file=sys.stderr)
            return 1
        print("Configuração OK.")
        return 0
    if a.cmd == "entrada":
        try:
            print(json.dumps(resolver(a.texto, a.vagas), ensure_ascii=False))
        except ValueError as e:
            print(f"ERRO: {e}", file=sys.stderr)
            return 1
        return 0
    texto = Path(a.arquivo).read_text(encoding="utf-8")
    erros = validar_saida(texto)
    if erros:
        for x in erros:
            print(f"{a.arquivo}: {x}", file=sys.stderr)
        return 1
    descricao = Path(a.descricao).read_text(encoding="utf-8")
    if not descricao.strip():
        print(f"{a.descricao}: texto da vaga vazio", file=sys.stderr)
        return 1
    guardada = caminho_descricao(a.vagas, a.link, a.empresa, a.cargo)
    guardada.parent.mkdir(parents=True, exist_ok=True)
    guardada.write_text(descricao, encoding="utf-8")
    dest = caminho_triagem(a.vagas, a.data, a.empresa, a.cargo)
    dest.write_text(texto, encoding="utf-8")
    print(dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
