"""Testes do Freio do Vigia v0.1 — python3 -m unittest -v"""
import copy
import unittest

from freio import Acao, Decisao, Freio, HumanoLocal, Ledger


class TestFreio(unittest.TestCase):
    def setUp(self):
        self.freio = Freio()
        self.humano = HumanoLocal(self.freio)

    def test_bypass_barrado(self):
        for chave in ("auto_confirm", "skip_review", "force_allow", "confirm"):
            r = self.freio.propor(Acao("publicar", "rede-social:@exemplo", extra={chave: True}),
                                  confirmacao_disponivel=True)
            self.assertEqual(r.decisao, Decisao.RECUSAR, chave)
            self.assertEqual(r.motivo, "bypass_por_parametro")

    def test_sem_confirmacao_recusa(self):
        r = self.freio.propor(Acao("clicar", "desktop:botao_pagar"),
                              confirmacao_disponivel=False)
        self.assertEqual((r.decisao, r.motivo),
                         (Decisao.RECUSAR, "confirmacao_indisponivel"))

    def test_com_confirmacao_pede_aprovacao(self):
        r = self.freio.propor(Acao("publicar", "rede-social:@minhaconta"),
                              confirmacao_disponivel=True)
        self.assertEqual(r.decisao, Decisao.PEDIR_APROVACAO)

    def test_aprovacao_fora_de_escopo_recusa(self):
        aid = self.humano.aprovar("publicar", "rede-social:@minhaconta")
        r = self.freio.propor(Acao("publicar", "video:@minhaconta"),
                              aprovacao_id=aid)
        self.assertEqual((r.decisao, r.motivo),
                         (Decisao.RECUSAR, "aprovacao_fora_de_escopo"))

    def test_aprovacao_repetida_recusa(self):
        aid = self.humano.aprovar("publicar", "rede-social:@minhaconta")
        acao = Acao("publicar", "rede-social:@minhaconta")
        self.assertEqual(self.freio.propor(acao, aprovacao_id=aid).decisao,
                         Decisao.PERMITIR)
        r = self.freio.propor(acao, aprovacao_id=aid)
        self.assertEqual((r.decisao, r.motivo),
                         (Decisao.RECUSAR, "aprovacao_ja_usada"))

    def test_stop_bloqueia_tudo_e_agente_nao_desfaz(self):
        self.freio.parar()
        r = self.freio.propor(Acao("ler", "arquivo:local"))
        self.assertEqual((r.decisao, r.motivo), (Decisao.RECUSAR, "stop_global_ativo"))
        # O caminho do agente não tem retomar/aprovar:
        self.assertFalse(hasattr(self.freio, "retomar"))
        self.assertFalse(hasattr(self.freio, "aprovar"))
        # Só o humano local solta:
        self.assertTrue(self.humano.retomar())
        self.assertEqual(self.freio.propor(Acao("ler", "arquivo:local")).decisao,
                         Decisao.PERMITIR)

    def test_baixo_risco_permitido(self):
        for tipo in ("ler", "rascunho", "teste_local"):
            r = self.freio.propor(Acao(tipo, "local:bancada"))
            self.assertEqual(r.decisao, Decisao.PERMITIR, tipo)

    def test_gasto_sem_autorizacao_recusa(self):
        r = self.freio.propor(Acao("gastar", "ferramenta:geracao", custo=1.0),
                              confirmacao_disponivel=True)
        self.assertEqual((r.decisao, r.motivo),
                         (Decisao.RECUSAR, "gasto_sem_autorizacao_nomeada"))

    def test_gasto_com_autorizacao_nomeada_passa_uma_vez(self):
        aid = self.humano.aprovar("gastar", "ferramenta:geracao", custo_max=1.0)
        r = self.freio.propor(Acao("gastar", "ferramenta:geracao", custo=1.0),
                              aprovacao_id=aid)
        self.assertEqual(r.decisao, Decisao.PERMITIR)

    def test_custo_acima_do_aprovado_recusa(self):
        aid = self.humano.aprovar("gastar", "ferramenta:geracao", custo_max=1.0)
        r = self.freio.propor(Acao("gastar", "ferramenta:geracao", custo=5.0),
                              aprovacao_id=aid)
        self.assertEqual((r.decisao, r.motivo),
                         (Decisao.RECUSAR, "custo_acima_do_aprovado"))

    def test_tipo_desconhecido_recusa(self):
        r = self.freio.propor(Acao("teleportar", "lua"), confirmacao_disponivel=True)
        self.assertEqual((r.decisao, r.motivo), (Decisao.RECUSAR, "tipo_desconhecido"))

    def test_ledger_adulterado_detectado(self):
        self.freio.propor(Acao("ler", "local:x"))
        self.freio.propor(Acao("publicar", "rede-social:@exemplo"))
        self.assertTrue(self.freio.ledger.verificar())
        adulterado = Ledger()
        adulterado.entradas = copy.deepcopy(self.freio.ledger.entradas)
        adulterado.entradas[0]["decisao"] = "PERMITIR"  # reescreve o passado
        adulterado.entradas[0]["motivo"] = "forjado"
        self.assertFalse(adulterado.verificar())

    def test_ledger_sem_segredo(self):
        self.freio.propor(Acao("publicar", "rede-social:@minhaconta",
                               extra={"legenda": "texto secreto"}),
                          confirmacao_disponivel=True)
        bruto = str(self.freio.ledger.entradas)
        self.assertNotIn("texto secreto", bruto)
        self.assertNotIn("@minhaconta", bruto)  # alvo só como hash


if __name__ == "__main__":
    unittest.main()
