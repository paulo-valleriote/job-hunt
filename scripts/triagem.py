#!/usr/bin/env python3
"""Apoio ao comando /triagem: gate, classificação da entrada, validação e gravação.

  triagem.py check [--busca ..] [--excluidas ..] [--perfil ..]
  triagem.py entrada <número|link|texto> [--vagas private/vagas]
      resolve a entrada do /triagem e do /curriculo; imprime JSON
      {tipo: numero|link|texto|vazio, link, empresa, cargo, texto_salvo}
  triagem.py salvar <arquivo> --empresa E --cargo C --descricao <texto da vaga> [--link L]
      [--vagas private/vagas] [--data AAAA-MM-DD] [--perfil profile_truth.md]
  triagem.py responder --triagem <arquivo> --requisito R
      --resposta experiencia|projeto|conhecimento|nao-tenho|nao-respondida [--onde X] [--oque Y]
      grava no perfil o que o usuário disse e atualiza a triagem
  triagem.py gate [--link L] [--empresa E --cargo C] [--vagas private/vagas]
      exit 0 = o /curriculo pode rodar; 1 = há lacuna sem pergunta; 3 = falta triar a vaga

Lacunas: uma por linha, "- <requisito> | obrigatório|diferencial | não tenho|não está registrado|não respondida".
"""
import argparse, hashlib, json, re, sys, unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validar_config  # noqa: E402
from anti_invencao import _norm, _titulo  # noqa: E402

PERFIL = ROOT / "private/perfil/profile_truth.md"
VAGAS = ROOT / "private/vagas"
URL_RE = re.compile(r"^https?://\S+$")
NOTA_RE = re.compile(r"Nota de aderência:\s*(\d+(?:[.,]\d+)?)\s*/\s*10", re.I)
LACUNA_RE = re.compile(r"^-\s+([^|\s].*?)\s*\|\s*(obrigatório|diferencial)\s*"
                       r"\|\s*(não tenho|não está registrado|não respondida)\s*$", re.I)
SEM_LACUNAS_RE = re.compile(r"^(?:-\s*)?nenhuma lacuna\b[^|]*$", re.I)
SEM_LACUNAS = "Nenhuma lacuna identificada."
TIPOS_DE_RESPOSTA = {"experiencia": "experiência profissional", "projeto": "projeto pessoal",
                     "conhecimento": "conhecimento"}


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
    link = link.strip()
    u = urlsplit(link if "://" in link else f"https://{link}")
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


def lacunas(texto):
    """[(requisito, tipo, situação)] da seção Lacunas; ValueError se alguma linha foge do formato."""
    linhas = [l.strip() for l in (_secao(texto, "Lacunas") or "").splitlines() if l.strip()]
    if len(linhas) == 1 and SEM_LACUNAS_RE.match(linhas[0]):
        return []
    itens = []
    for linha in linhas:
        m = LACUNA_RE.match(linha)
        if not m:
            raise ValueError(f"lacuna fora do formato '- requisito | obrigatório|diferencial | "
                             f"não tenho|não está registrado|não respondida': {linha}")
        itens.append((m[1], m[2].lower(), m[3].lower()))
    return itens


def _com_lacunas(texto, itens):
    """O texto da triagem com a seção Lacunas reescrita."""
    corpo = "\n".join(f"- {r} | {tipo} | {sit}" for r, tipo, sit in itens) or SEM_LACUNAS
    m = re.search(r"^##\s+Lacunas\s*$\n?(.*?)(?=^##\s|\Z)", texto, re.M | re.S | re.I)
    resto = texto[m.end():]
    return texto[:m.start()] + "## Lacunas\n" + corpo + "\n" + ("\n" + resto if resto else "")


def _linhas_da_secao(linhas, nome):
    """(início, fim, nível) da seção `nome` (título normalizado, sem parênteses); None se não existe."""
    ini = nivel = None
    comentario = False
    for i, linha in enumerate(linhas):
        t = None if comentario else _titulo(linha.lstrip("\ufeff").rstrip("\r\n"))
        if "<!--" in linha or "-->" in linha:
            comentario = linha.rfind("<!--") > linha.rfind("-->")
        if t and ini is not None and t[0] <= nivel:
            return ini, i
        if t and ini is None and t[1] == nome:
            ini, nivel = i, t[0]
    return None if ini is None else (ini, len(linhas))


def inserir_no_perfil(perfil, titulo, linha):
    """Acrescenta `linha` ao fim da seção `titulo`, com o fim de linha do trecho; nada mais muda."""
    dados = Path(perfil).read_bytes()
    linhas = [l.decode("utf-8") for l in dados.splitlines(keepends=True)]
    padrao = "\r\n" if b"\r\n" in dados else "\n"
    secao = _linhas_da_secao(linhas, _norm(titulo))
    if secao is None:
        antes = "" if not linhas or linhas[-1].endswith(("\n", "\r")) else padrao
        linhas.append(f"{antes}{padrao}## {titulo}{padrao}{linha}{padrao}")
    else:
        ultima = max(i for i in range(*secao) if linhas[i].strip())
        eol = linhas[ultima][len(linhas[ultima].rstrip("\r\n")):]
        if eol:
            linhas.insert(ultima + 1, linha + eol)
        else:
            linhas[ultima] += padrao + linha
    Path(perfil).write_bytes("".join(linhas).encode("utf-8"))


def _lacunas_conhecidas(perfil_texto):
    """Requisitos de 'Lacunas conhecidas', com e sem o qualificador final entre parênteses."""
    linhas = perfil_texto.splitlines()
    secao = _linhas_da_secao(linhas, "lacunas conhecidas")
    conhecidas = set()
    for linha in linhas[secao[0] + 1:secao[1]] if secao else []:
        item = re.sub(r"^\s*-\s*", "", linha).strip().rstrip(".")
        conhecidas |= {_norm(item), _norm(re.sub(r"\s*\([^()]*\)$", "", item))}
    return conhecidas - {""}


def responder(triagem, requisito, resposta, perfil, data, onde="", oque=""):
    """Grava no perfil o que o usuário disse sobre uma lacuna e atualiza a triagem."""
    triagem = Path(triagem)
    texto = triagem.read_text(encoding="utf-8")
    itens = lacunas(texto)
    i = next((i for i, x in enumerate(itens) if _norm(x[0]) == _norm(requisito)), None)
    if i is None:
        raise ValueError(f"'{requisito}' não está nas lacunas de {triagem.name}")
    requisito, tipo, _ = itens[i]
    onde, oque = " ".join(onde.split()), " ".join(oque.split())
    if resposta == "nao-respondida":
        itens[i] = (requisito, tipo, "não respondida")
    elif resposta == "nao-tenho":
        inserir_no_perfil(perfil, "Lacunas conhecidas",
                          f"- {requisito} (não tenho; informado pelo usuário em {data})")
        itens[i] = (requisito, tipo, "não tenho")
    else:
        if not oque or (not onde and resposta != "conhecimento"):
            raise ValueError("diga --oque (e --onde, em experiência ou projeto) com as palavras do usuário")
        rotulo = TIPOS_DE_RESPOSTA[resposta]
        inserir_no_perfil(perfil, "Adendos", f"- {data}: {rotulo} — onde: {onde or 'não informado'} — "
                                             f"o quê: {oque} — origem: informado pelo usuário")
        del itens[i]
    texto = _com_lacunas(texto, itens)
    if resposta in TIPOS_DE_RESPOSTA:
        if _secao(texto, "Lacunas respondidas") is None:
            texto = texto.rstrip("\n") + "\n\n## Lacunas respondidas\n"
        texto = texto.rstrip("\n") + f"\n- {requisito} | {tipo} | {TIPOS_DE_RESPOSTA[resposta]}\n"
    triagem.write_text(texto, encoding="utf-8")


def achar_triagem(vagas, link="", empresa="", cargo=""):
    """A triagem mais recente da vaga: pelo link; sem link gravado, por empresa e cargo."""
    arqs = sorted(Path(vagas).glob("*-triagem-*.md"), reverse=True)
    gravado = {p: re.search(r"^Link:\s*(\S+)", p.read_text(encoding="utf-8"), re.M) for p in arqs}
    if link:
        for p in arqs:
            if gravado[p] and chave_link(gravado[p][1]) == chave_link(link):
                return p
    if empresa and cargo:
        sufixo = f"-triagem-{_slug(empresa)}-{_slug(cargo)}.md"
        return next((p for p in arqs if p.name.endswith(sufixo) and not (link and gravado[p])), None)
    return None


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
        elif nome == "Lacunas":
            try:
                lacunas(texto)
            except ValueError as e:
                erros.append(str(e))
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
    s.add_argument("--perfil", default=str(PERFIL))
    q = sub.add_parser("responder")
    q.add_argument("--triagem", required=True)
    q.add_argument("--requisito", required=True)
    q.add_argument("--resposta", required=True, choices=(*TIPOS_DE_RESPOSTA, "nao-tenho", "nao-respondida"))
    q.add_argument("--onde", default="")
    q.add_argument("--oque", default="")
    q.add_argument("--perfil", default=str(PERFIL))
    q.add_argument("--data", default=date.today().isoformat())
    g = sub.add_parser("gate")
    g.add_argument("--link", default="")
    g.add_argument("--empresa", default="")
    g.add_argument("--cargo", default="")
    g.add_argument("--vagas", default=str(VAGAS))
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
    if a.cmd == "responder":
        try:
            responder(a.triagem, a.requisito, a.resposta, a.perfil, a.data, a.onde, a.oque)
        except (ValueError, OSError) as e:
            print(f"ERRO: {e}", file=sys.stderr)
            return 1
        print("registrado")
        return 0
    if a.cmd == "gate":
        arq = achar_triagem(a.vagas, a.link, a.empresa, a.cargo)
        try:
            itens = lacunas(arq.read_text(encoding="utf-8")) if arq else None
        except ValueError:
            itens = None
        if itens is None:
            print("a vaga não tem triagem salva no formato atual: faça a triagem antes", file=sys.stderr)
            return 3
        abertas = [r for r, _, sit in itens if sit == "não está registrado"]
        if abertas:
            print(f"lacunas sem pergunta em {arq}:", *[f"- {r}" for r in abertas], sep="\n", file=sys.stderr)
            return 1
        print(f"ok: {arq}")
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
    if Path(a.perfil).is_file():
        conhecidas = _lacunas_conhecidas(Path(a.perfil).read_text(encoding="utf-8-sig"))
        itens = lacunas(texto)
        if any(_norm(r) in conhecidas for r, _, _ in itens):
            texto = _com_lacunas(texto, [(r, tp, "não tenho" if _norm(r) in conhecidas else sit)
                                         for r, tp, sit in itens])
    if a.link:
        texto = re.sub(r"\A(.*\n)", lambda m: f"{m[1]}Link: {a.link}\n", texto, count=1)
    dest = caminho_triagem(a.vagas, a.data, a.empresa, a.cargo)
    dest.write_text(texto, encoding="utf-8")
    print(dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
