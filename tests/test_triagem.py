"""Testes do /triagem (scripts/triagem.py).
Seams: preflight() (gate), classificar_entrada(), caminho_triagem(), validar_saida() e a CLI
(entrada, salvar, responder, gate).
Só fixtures fictícias em diretório temporário; sem rede, sem vendor/, sem private/ real."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import triagem as t  # noqa: E402
from tests.test_validar_config import BUSCA_OK, EXC_OK  # noqa: E402

SAIDA_OK = """\
# Triagem: Acme Corp, Dev Backend
Nota de aderência: 7.5/10

## Motivos
- Python consta no perfil.

## Lacunas
- Kubernetes | obrigatório | não está registrado
"""


def montar(d, busca=BUSCA_OK, exc=EXC_OK, perfil="# Perfil fictício\n"):
    d = Path(d)
    (d / "busca.yaml").write_text(busca, encoding="utf-8")
    (d / "exc.md").write_text(exc, encoding="utf-8")
    if perfil is not None:
        (d / "profile_truth.md").write_text(perfil, encoding="utf-8")
    return d / "busca.yaml", d / "exc.md", d / "profile_truth.md"


class Preflight(unittest.TestCase):
    def test_config_completa_passa(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(t.preflight(*montar(d)), [])

    def test_placeholders_bloqueiam(self):
        with tempfile.TemporaryDirectory() as d:
            probs = t.preflight(*montar(d, busca=BUSCA_OK.replace("pleno", "EXEMPLO pleno")))
            self.assertTrue(any("senioridade" in str(p) for p in probs))

    def test_sem_profile_truth_bloqueia(self):
        with tempfile.TemporaryDirectory() as d:
            probs = t.preflight(*montar(d, perfil=None))
            self.assertTrue(any("profile_truth" in str(p) for p in probs))


class Entrada(unittest.TestCase):
    def test_link(self):
        self.assertEqual(t.classificar_entrada("https://x.com/job/1"), "link")

    def test_texto(self):
        self.assertEqual(t.classificar_entrada("Vaga de Dev\nRequisitos: Python"), "texto")

    def test_link_com_texto_ao_redor_e_texto(self):
        self.assertEqual(t.classificar_entrada("veja https://x.com/1 e a vaga pede Go"), "texto")

    def test_vazio(self):
        self.assertEqual(t.classificar_entrada("  "), "vazio")

    def test_numero_da_ultima_busca(self):
        self.assertEqual(t.classificar_entrada(" 3 "), "numero")


class Caminho(unittest.TestCase):
    def test_slug_e_data(self):
        p = t.caminho_triagem(Path("v"), "2026-11-08", "Acme Corp", "Dev Backend Sênior")
        self.assertEqual(p, Path("v/2026-11-08-triagem-acme-corp-dev-backend-senior.md"))


class Saida(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(t.validar_saida(SAIDA_OK), [])

    def test_sem_nota(self):
        self.assertTrue(t.validar_saida(SAIDA_OK.replace("Nota de aderência: 7.5/10", "")))

    def test_nota_fora_da_faixa(self):
        self.assertTrue(t.validar_saida(SAIDA_OK.replace("7.5/10", "11/10")))

    def test_sem_lacunas(self):
        self.assertTrue(t.validar_saida(SAIDA_OK.split("## Lacunas")[0]))

    def test_lacunas_vazias(self):
        self.assertTrue(t.validar_saida(SAIDA_OK.split("- Kubernetes")[0]))

    def lacunas(self, corpo):
        return t.validar_saida(SAIDA_OK.split("- Kubernetes")[0] + corpo)

    def test_lacuna_exige_requisito_tipo_e_situacao(self):
        self.assertEqual(self.lacunas("- Go | diferencial | não tenho\n- Kafka | obrigatório | não respondida\n"), [])
        for ruim in ("- Go\n", "- Go | obrigatório\n", "- Go | talvez | não tenho\n",
                     "- Go | obrigatório | ?\n", "- | obrigatório | não tenho\n"):
            self.assertTrue(self.lacunas(ruim), ruim)

    def test_declaracao_de_que_nao_ha_lacunas(self):
        self.assertEqual(self.lacunas("Nenhuma lacuna identificada.\n"), [])
        self.assertEqual(self.lacunas("- Nenhuma lacuna identificada.\n"), [])
        self.assertTrue(self.lacunas("- Nenhuma lacuna identificada.\n- Go\n"))


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/triagem.py"), *args],
                              capture_output=True, text=True)

    def test_check_recusa_com_placeholder(self):
        with tempfile.TemporaryDirectory() as d:
            b, e, p = montar(d, busca=BUSCA_OK.replace("remoto", "EXEMPLO remoto"))
            r = self.run_cli("check", "--busca", str(b), "--excluidas", str(e), "--perfil", str(p))
            self.assertEqual(r.returncode, 1)
            self.assertIn("regime", r.stderr)

    def test_check_ok(self):
        with tempfile.TemporaryDirectory() as d:
            b, e, p = montar(d)
            r = self.run_cli("check", "--busca", str(b), "--excluidas", str(e), "--perfil", str(p))
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_salvar_valida_e_grava(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "saida.md"
            src.write_text(SAIDA_OK, encoding="utf-8")
            r = self.run_cli("salvar", str(src), "--vagas", d, "--data", "2026-11-08",
                             "--empresa", "Acme", "--cargo", "Dev", "--descricao", str(src),
                             "--perfil", str(Path(d) / "sem-perfil.md"))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((Path(d) / "2026-11-08-triagem-acme-dev.md").is_file())

    def test_salvar_recusa_saida_invalida(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "saida.md"
            src.write_text("sem estrutura", encoding="utf-8")
            r = self.run_cli("salvar", str(src), "--vagas", d, "--data", "2026-11-08",
                             "--empresa", "A", "--cargo", "B", "--descricao", str(src),
                             "--perfil", str(Path(d) / "sem-perfil.md"))
            self.assertEqual(r.returncode, 1)
            self.assertEqual([f for f in Path(d).glob("*triagem*")], [])

BUSCA_MD = """# Busca de vagas 2026-11-08

# Candidatura simplificada

## 1. Dev Backend
- Empresa: Acme Corp
- Link: https://www.linkedin.com/jobs/view/4487014884/

## 2. Dev Go
- Empresa: Beta SA
- Link: https://boards.example.test/jobs?gh_jid=22

# Resumo da rodada
"""


class TextoDaVaga(unittest.TestCase):
    """Cada chamada é um processo novo, como numa sessão nova."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        (self.d / "2026-11-01-busca.md").write_text("## 1. Antiga\n- Empresa: X\n- Link: https://x.test/1\n")
        (self.d / "2026-11-08-busca.md").write_text(BUSCA_MD)
        (self.d / "saida.md").write_text(SAIDA_OK)
        (self.d / "desc.txt").write_text("Descrição fictícia da vaga: Go e filas.")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/triagem.py"), *args,
                               "--vagas", str(self.d)], capture_output=True, text=True)

    def resolver(self, entrada):
        r = self.run_cli("entrada", entrada)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def salvar(self, empresa, cargo, link=None):
        extra = ["--link", link] if link else []
        r = self.run_cli("salvar", str(self.d / "saida.md"), "--empresa", empresa, "--cargo", cargo,
                         "--descricao", str(self.d / "desc.txt"), "--data", "2026-11-08",
                         "--perfil", str(self.d / "sem-perfil.md"), *extra)
        self.assertEqual(r.returncode, 0, r.stderr)

    def texto(self, r):
        return Path(r["texto_salvo"]).read_text()

    def test_numero_devolve_link_empresa_e_cargo_da_ultima_busca(self):
        r = self.resolver("1")
        self.assertEqual((r["tipo"], r["link"], r["empresa"], r["cargo"], r["texto_salvo"]),
                         ("numero", "https://www.linkedin.com/jobs/view/4487014884/", "Acme Corp",
                          "Dev Backend", None))

    def test_numero_de_vaga_ja_triada_devolve_o_texto_salvo(self):
        self.salvar("ACME", "Pessoa Desenvolvedora",
                    "https://linkedin.com/jobs/view/dev-backend-4487014884?trk=x")
        r = self.resolver("1")
        self.assertIn("Go e filas", self.texto(r))
        self.assertEqual(Path(r["texto_salvo"]).parent, self.d / "descricoes")

    def test_link_reaproveita_o_texto_ignorando_rastreio(self):
        self.salvar("Beta SA", "Dev Go", "https://boards.example.test/jobs?gh_jid=22")
        r = self.resolver("http://www.boards.example.test/jobs/?utm_source=a&gh_jid=22")
        self.assertIn("Go e filas", self.texto(r))
        self.assertIsNone(self.resolver("https://boards.example.test/jobs?gh_jid=23")["texto_salvo"])

    def test_link_gravado_sem_protocolo_e_o_mesmo(self):
        self.salvar("Beta SA", "Dev Go", "WWW.Boards.example.test/jobs?gh_jid=22")
        self.assertIn("Go e filas", self.texto(self.resolver("2")))

    def test_sem_link_a_chave_e_empresa_e_cargo(self):
        (self.d / "2026-11-09-busca.md").write_text("## 1. Dev Go\n- Empresa: Beta SA\n- Link: \n")
        self.salvar("Beta SA", "Dev Go")
        self.assertIn("Go e filas", self.texto(self.resolver("1")))

    def test_numero_fora_da_lista(self):
        for n in ("0", "3"):
            r = self.run_cli("entrada", n)
            self.assertEqual(r.returncode, 1, n)
            self.assertIn("2026-11-08-busca.md", r.stderr)

    def test_numero_sem_arquivo_de_busca(self):
        for f in self.d.glob("*-busca.md"):
            f.unlink()
        r = self.run_cli("entrada", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("/busca", r.stderr)

    def test_texto_e_vazio(self):
        self.assertEqual(self.resolver("Vaga de Dev com Python")["tipo"], "texto")
        self.assertEqual(self.resolver("  ")["tipo"], "vazio")

# CRLF e LF convivem no mesmo arquivo, e a última linha não tem quebra.
PERFIL_MISTO = ("\ufeff# Perfil\r\n## Lacunas conhecidas\r\n- Rust\r\n- AWS (EKS)\r\n\r\n"
                "## Regras de comunicação\n- x\n\n## Adendos (detalhes lembrados depois)\n- 2026-01-01: algo\n\n"
                "## Termos proibidos\r\n- Zzz").encode("utf-8")


class Entrevista(unittest.TestCase):
    LACUNAS = ("- Kubernetes | obrigatório | não está registrado\n"
               "- Terraform | diferencial | não está registrado\n")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.perfil = self.d / "perfil.md"
        self.perfil.write_bytes(PERFIL_MISTO)
        self.triagem = self.d / "2026-11-08-triagem-acme-dev.md"

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/triagem.py"), *args],
                              capture_output=True, text=True)

    def salvar(self, lacunas=LACUNAS, link="https://x.test/vaga/1"):
        src = self.d / "saida.md"
        src.write_text(SAIDA_OK.split("- Kubernetes")[0] + lacunas, encoding="utf-8")
        r = self.run_cli("salvar", str(src), "--empresa", "Acme", "--cargo", "Dev", "--descricao", str(src),
                         "--link", link, "--vagas", str(self.d), "--data", "2026-11-08",
                         "--perfil", str(self.perfil))
        self.assertEqual(r.returncode, 0, r.stderr)

    def responder(self, requisito, resposta, *extra):
        return self.run_cli("responder", "--triagem", str(self.triagem), "--requisito", requisito,
                            "--resposta", resposta, "--perfil", str(self.perfil), "--data", "2026-11-09", *extra)

    def gate(self, *args):
        return self.run_cli("gate", "--vagas", str(self.d), *args)

    def test_resposta_positiva_altera_so_o_trecho_inserido(self):
        self.salvar()
        r = self.responder("Kubernetes", "projeto", "--onde", "homelab fictício", "--oque", "subi um cluster Kubernetes")
        self.assertEqual(r.returncode, 0, r.stderr)
        novo = ("- 2026-11-09: projeto pessoal — onde: homelab fictício — o quê: subi um cluster Kubernetes "
                "— origem: informado pelo usuário\n").encode("utf-8")
        self.assertEqual(self.perfil.read_bytes(),
                         PERFIL_MISTO.replace(b"- 2026-01-01: algo\n", b"- 2026-01-01: algo\n" + novo))

    def test_nao_tenho_vai_para_lacunas_conhecidas_com_o_fim_de_linha_do_trecho(self):
        self.salvar()
        r = self.responder("Terraform", "nao-tenho")
        self.assertEqual(r.returncode, 0, r.stderr)
        novo = "- Terraform (não tenho; informado pelo usuário em 2026-11-09)\r\n".encode("utf-8")
        self.assertEqual(self.perfil.read_bytes(),
                         PERFIL_MISTO.replace(b"- AWS (EKS)\r\n", b"- AWS (EKS)\r\n" + novo))
        self.assertIn("- Terraform | diferencial | não tenho", self.triagem.read_text())

    def test_secao_no_fim_do_arquivo_sem_quebra_de_linha(self):
        self.perfil.write_bytes(b"## Adendos\r\n- a")
        self.salvar()
        self.responder("Kubernetes", "conhecimento", "--oque", "estudei Kubernetes")
        dados = self.perfil.read_bytes()
        self.assertTrue(dados.startswith(b"## Adendos\r\n- a\r\n- 2026-11-09: conhecimento"), dados)
        self.assertFalse(dados.endswith(b"\n"))
        self.assertIn("onde: não informado".encode("utf-8"), dados)

    def test_experiencia_e_projeto_exigem_onde_e_o_que(self):
        self.salvar()
        for resposta, extra in (("experiencia", ["--oque", "x"]), ("projeto", ["--onde", "y"]), ("conhecimento", [])):
            r = self.responder("Kubernetes", resposta, *extra)
            self.assertEqual(r.returncode, 1, resposta)
        self.assertEqual(self.perfil.read_bytes(), PERFIL_MISTO)

    def test_requisito_que_nao_esta_na_triagem_nao_grava_nada(self):
        self.salvar()
        self.assertEqual(self.responder("Cobol", "nao-tenho").returncode, 1)
        self.assertEqual(self.perfil.read_bytes(), PERFIL_MISTO)

    def test_lacuna_ja_conhecida_nao_e_perguntada_de_novo(self):
        self.salvar("- rust | obrigatório | não está registrado\n- AWS (EKS) | diferencial | não está registrado\n")
        texto = self.triagem.read_text()
        self.assertIn("- rust | obrigatório | não tenho", texto)
        self.assertIn("- AWS (EKS) | diferencial | não tenho", texto)
        self.assertEqual(self.gate("--link", "https://x.test/vaga/1").returncode, 0)

    def test_gate(self):
        self.assertEqual(self.gate("--empresa", "Acme", "--cargo", "Dev").returncode, 3)  # sem triagem
        self.salvar()
        r = self.gate("--link", "http://www.x.test/vaga/1/")
        self.assertEqual(r.returncode, 1)
        self.assertIn("Kubernetes", r.stderr)
        self.assertIn("Terraform", r.stderr)
        self.responder("Kubernetes", "experiencia", "--onde", "Acme", "--oque", "operei Kubernetes")
        self.responder("Terraform", "nao-respondida")
        self.assertEqual(self.gate("--link", "https://x.test/vaga/1").returncode, 0)
        self.assertEqual(self.gate("--empresa", "Acme", "--cargo", "Dev").returncode, 0)
        texto = self.triagem.read_text()
        self.assertIn("- Terraform | diferencial | não respondida", texto)
        self.assertIn("## Lacunas respondidas\n- Kubernetes | obrigatório | experiência profissional", texto)
        self.assertEqual(t.validar_saida(texto), [])

    def test_todas_respondidas_declara_que_nao_ha_lacunas(self):
        self.salvar("- Kubernetes | obrigatório | não está registrado\n")
        self.responder("Kubernetes", "conhecimento", "--oque", "estudei Kubernetes")
        self.assertEqual(t.validar_saida(self.triagem.read_text()), [])
        self.assertIn("Nenhuma lacuna identificada.", self.triagem.read_text())

    def test_triagem_de_outro_link_nao_libera(self):
        self.salvar("Nenhuma lacuna identificada.\n")
        self.assertEqual(self.gate("--link", "https://x.test/vaga/2", "--empresa", "Acme", "--cargo", "Dev").returncode, 3)

    def test_triagem_no_formato_antigo_pede_nova_triagem(self):
        self.triagem.write_text(SAIDA_OK.replace(" | obrigatório | não está registrado", ": falta"))
        self.assertEqual(self.gate("--empresa", "Acme", "--cargo", "Dev").returncode, 3)


if __name__ == "__main__":
    unittest.main()
