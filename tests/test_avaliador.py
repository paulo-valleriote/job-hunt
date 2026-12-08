"""Testes do ciclo avaliador/revisão (scripts/avaliador.py).
Seams: validar_avaliacao(), decidir(), finalizar(), reiniciar() (pasta temporária com versões fictícias) e a CLI."""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import avaliador as a  # noqa: E402

AV = {"nota": 7, "pontos_fortes": ["Python"], "palavras_chave": ["python", "api"],
      "lacunas_de_fato": [], "problemas_de_redacao": ["resumo longo"], "sem_respaldo": []}
INVENCAO = [{"frase": "Liderei 40 pessoas", "motivo": "o perfil não cita liderança"}]


def avs(*notas, **ultima):
    """Avaliações em ordem; os campos extras valem para a última."""
    r = [{**AV, "nota": n} for n in notas]
    r[-1].update(ultima)
    return r


def versao(pasta, n, nota, marca=None, **campos):
    d = Path(pasta) / "versoes" / f"v{n}"
    d.mkdir(parents=True)
    (d / "resume.json").write_text(json.dumps({"marca": marca or f"v{n}"}))
    (d / "avaliacao.json").write_text(json.dumps({**AV, "nota": nota, **campos}))


class Validar(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(a.validar_avaliacao(AV), [])

    def test_nota_fora_da_faixa(self):
        self.assertTrue(a.validar_avaliacao({**AV, "nota": 11}))
        self.assertTrue(a.validar_avaliacao({**AV, "nota": 0.5}))

    def test_todos_os_campos_sao_obrigatorios(self):
        for campo in ("nota", "pontos_fortes", "palavras_chave", "lacunas_de_fato",
                      "problemas_de_redacao", "sem_respaldo"):
            d = dict(AV); del d[campo]
            self.assertTrue(a.validar_avaliacao(d), campo)

    def test_sem_respaldo_exige_frase_e_motivo(self):
        self.assertEqual(a.validar_avaliacao({**AV, "sem_respaldo": INVENCAO}), [])
        for ruim in (["frase solta"], [{"frase": "x"}], [{"motivo": "y"}], [{"frase": "", "motivo": "y"}]):
            self.assertTrue(a.validar_avaliacao({**AV, "sem_respaldo": ruim}), ruim)

    def test_nao_e_objeto(self):
        self.assertTrue(a.validar_avaliacao([]))


class Decidir(unittest.TestCase):
    def parada(self, avaliacoes, trecho, **kw):
        acao, motivo = a.decidir(avaliacoes, **kw)
        self.assertEqual(acao, "parar", motivo)
        self.assertIn(trecho, motivo)

    def revisa(self, avaliacoes, **kw):
        self.assertEqual(a.decidir(avaliacoes, **kw), ("revisar", ""))

    def test_regra_1_teto(self):
        self.revisa(avs(5, 6, 7))
        self.parada(avs(5, 6, 7, 8), "máximo")
        self.parada(avs(5, 6), "máximo", max_rev=1)

    def test_regra_2_sem_respaldo_pede_revisao(self):
        self.revisa(avs(7, sem_respaldo=INVENCAO))

    def test_regra_3_alvo(self):
        self.parada(avs(8.5), "alvo")
        self.parada(avs(9), "alvo")

    def test_regra_4_so_lacunas_de_fato(self):
        so_lacunas = {"lacunas_de_fato": ["Kubernetes"], "problemas_de_redacao": []}
        self.parada(avs(5, **so_lacunas), "lacunas de fato")
        self.parada(avs(5, 6, **so_lacunas), "lacunas de fato")
        self.revisa(avs(5, lacunas_de_fato=["Kubernetes"]))
        self.revisa(avs(5, problemas_de_redacao=[]))

    def test_regra_5_nao_melhorou(self):
        self.parada(avs(7, 7), "não melhorou")
        self.parada(avs(7, 6), "não melhorou")
        self.parada(avs(7, 8, 7.5), "não melhorou")  # compara com a melhor anterior

    def test_regra_6_revisar(self):
        self.revisa(avs(7))
        self.revisa(avs(6, 7))

    def test_ordem_teto_antes_de_sem_respaldo(self):
        self.parada(avs(5, 6, sem_respaldo=INVENCAO), "máximo", max_rev=1)

    def test_ordem_sem_respaldo_antes_de_alvo_lacunas_e_nao_melhora(self):
        self.revisa(avs(9, sem_respaldo=INVENCAO))
        self.revisa(avs(5, sem_respaldo=INVENCAO, lacunas_de_fato=["x"], problemas_de_redacao=[]))
        self.revisa(avs(7, 6, sem_respaldo=INVENCAO))

    def test_ordem_alvo_antes_de_lacunas(self):
        self.parada(avs(9, lacunas_de_fato=["x"], problemas_de_redacao=[]), "alvo")

    def test_ordem_lacunas_antes_de_nao_melhora(self):
        self.parada(avs(7, 6, lacunas_de_fato=["x"], problemas_de_redacao=[]), "lacunas de fato")


class Finalizar(unittest.TestCase):
    def test_entrega_a_de_melhor_nota_nao_a_ultima(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 6); versao(d, 2, 8); versao(d, 3, 7)
            r = a.finalizar(d)
            self.assertEqual(r, 2)
            self.assertEqual(json.loads((Path(d) / "resume.json").read_text())["marca"], "v2")
            rep = (Path(d) / "rating_report.md").read_text()
            for s in ("v1", "v2", "v3", "Entregue: v2", "Motivo da parada"):
                self.assertIn(s, rep)

    def test_empate_entrega_a_mais_antiga(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 7); versao(d, 2, 7)
            self.assertEqual(a.finalizar(d), 1)

    def test_entrega_a_melhor_entre_as_limpas(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 9, sem_respaldo=INVENCAO); versao(d, 2, 7); versao(d, 3, 7); versao(d, 4, 6)
            self.assertEqual(a.finalizar(d), 2)
            self.assertEqual(json.loads((Path(d) / "resume.json").read_text())["marca"], "v2")

    def test_nenhuma_limpa_falha_lista_e_nao_copia(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 9, sem_respaldo=INVENCAO)
            versao(d, 2, 8, sem_respaldo=[{"frase": "Reduzi 90%", "motivo": "métrica de outro escopo"}])
            (Path(d) / "curriculo.pdf").write_bytes(b"%PDF-da-versao-reprovada")
            with self.assertRaises(ValueError) as e:
                a.finalizar(d)
            for s in ("Liderei 40 pessoas", "o perfil não cita liderança", "Reduzi 90%", "métrica de outro escopo"):
                self.assertIn(s, str(e.exception))
                self.assertIn(s, (Path(d) / "rating_report.md").read_text())
            self.assertFalse((Path(d) / "resume.json").exists())
            self.assertFalse((Path(d) / "curriculo.pdf").exists())

    def test_relatorio_mostra_motivo_e_lacunas_de_fato(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 6, lacunas_de_fato=["Kubernetes"], problemas_de_redacao=[])
            a.finalizar(d)
            rep = (Path(d) / "rating_report.md").read_text()
            self.assertIn("Motivo da parada: só restam lacunas de fato", rep)
            self.assertIn("- Kubernetes", rep)

    def test_formato_anterior_pede_reinicio(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 6)
            (Path(d) / "versoes/v1/avaliacao.json").write_text(json.dumps(
                {"nota": 6, "pontos_fortes": [], "lacunas": [], "palavras_chave": []}))
            with self.assertRaisesRegex(ValueError, "reiniciar"):
                a.finalizar(d)

    def test_sem_versoes(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                a.finalizar(d)


class Reiniciar(unittest.TestCase):
    def test_arquiva_em_pasta_numerada_sem_sobrescrever(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            versao(d, 1, 6, marca="primeiro"); a.finalizar(d)
            primeiro = a.reiniciar(d)
            self.assertFalse((d / "versoes").exists())
            self.assertFalse((d / "rating_report.md").exists())
            with self.assertRaises(ValueError):  # nada para arquivar: não mexe no arquivo anterior
                a.reiniciar(d)
            versao(d, 1, 7, marca="segundo")
            segundo = a.reiniciar(d)
            self.assertNotEqual(primeiro, segundo)
            marca = lambda p: json.loads((p / "versoes/v1/resume.json").read_text())["marca"]
            self.assertEqual((marca(primeiro), marca(segundo)), ("primeiro", "segundo"))
            self.assertTrue((primeiro / "rating_report.md").is_file())
            self.assertTrue((primeiro / "resume.json").is_file())


class Ciclo(unittest.TestCase):
    """Regressão do laço do passo 8b: a cada versão, decidir; ao parar, finalizar."""

    def rodar(self, notas):
        with tempfile.TemporaryDirectory() as d:
            acao = None
            for n, nota in enumerate(notas, 1):
                versao(d, n, nota)
                acao, motivo = a.decidir(avs(*notas[:n]))
                if acao == "parar":
                    break
            entregue = a.finalizar(d)
            rep = (Path(d) / "rating_report.md").read_text()
            return acao, motivo, entregue, rep

    def test_nao_melhorou_para_e_entrega_a_melhor(self):
        acao, motivo, entregue, rep = self.rodar([8, 7])
        self.assertEqual(acao, "parar"); self.assertIn("não melhorou", motivo)
        self.assertEqual(entregue, 1)
        self.assertIn("Entregue: v1", rep)

    def test_melhora_ate_alvo_entrega_a_ultima(self):
        acao, _, entregue, _ = self.rodar([6, 7, 8.5])
        self.assertEqual(acao, "parar")
        self.assertEqual(entregue, 3)

    def test_teto_de_tres_revisoes(self):
        acao, motivo, entregue, _ = self.rodar([5, 6, 7, 7.8])
        self.assertEqual(acao, "parar"); self.assertIn("máximo", motivo)
        self.assertEqual(entregue, 4)


class Cli(unittest.TestCase):
    def run_cli(self, *args, env=None):
        return subprocess.run([sys.executable, str(ROOT / "scripts/avaliador.py"), *args],
                              capture_output=True, text=True, env={**os.environ, **(env or {})})

    def test_decidir_e_teto_por_env(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 5); versao(d, 2, 6)
            self.assertEqual(self.run_cli("decidir", d).stdout.split(":")[0].strip(), "revisar")
            r = self.run_cli("decidir", d, env={"JOBHUNT_MAX_REVISOES": "1"})
            self.assertTrue(r.stdout.startswith("parar"))

    def test_validar_cli(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "av.json"; f.write_text(json.dumps({**AV, "nota": 99}))
            self.assertEqual(self.run_cli("validar", str(f)).returncode, 1)
            f.write_text(json.dumps(AV))
            self.assertEqual(self.run_cli("validar", str(f)).returncode, 0)

    def test_feedback_para_quem_revisa_nunca_leva_lacunas_de_fato(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 5)
            versao(d, 2, 6, lacunas_de_fato=["Kubernetes"], sem_respaldo=INVENCAO)
            r = self.run_cli("feedback", d)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout), {
                "pontos_fortes": ["Python"], "palavras_chave": ["python", "api"],
                "problemas_de_redacao": ["resumo longo"], "sem_respaldo": INVENCAO})

    def test_finalizar_cli_sem_versao_limpa(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 9, sem_respaldo=INVENCAO)
            r = self.run_cli("finalizar", d)
            self.assertEqual(r.returncode, 1)
            self.assertIn("Liderei 40 pessoas", r.stderr)

    def test_reiniciar_cli(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 6)
            self.assertEqual(self.run_cli("reiniciar", d).returncode, 0)
            self.assertEqual(self.run_cli("reiniciar", d).returncode, 1)

    def test_finalizar_cli(self):
        with tempfile.TemporaryDirectory() as d:
            versao(d, 1, 6)
            self.assertEqual(self.run_cli("finalizar", d).returncode, 0)
            self.assertTrue((Path(d) / "rating_report.md").is_file())


if __name__ == "__main__":
    unittest.main()
