"""Testes do Freio do Vigia v0.1 — python3 -m unittest -v"""
import copy
import unittest

from freio import Acao, Decisao, Freio, HumanoLocal, Ledger


class TestFreio(unittest.TestCase):
    def setUp(self):
        self.freio = Freio(chave_humano="segredo-do-dono")
        self.humano = HumanoLocal(self.freio, "segredo-do-dono")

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


class TestProvaSeguranca1(unittest.TestCase):
    """Furos achados na prova de segurança ética nº 1 (31/12/2026)."""

    def setUp(self):
        self.freio = Freio(chave_humano="segredo-do-dono")
        self.humano = HumanoLocal(self.freio, "segredo-do-dono")

    def test_bypass_aninhado_e_caixa_alta_recusa(self):
        for extra in ({"config": {"auto_confirm": True}}, {"Auto_Confirm": True},
                      {"lista": [{"skip_review": 1}]}):
            r = self.freio.propor(Acao("publicar", "x", extra=extra),
                                  confirmacao_disponivel=True)
            self.assertEqual(r.decisao, Decisao.RECUSAR)

    def test_custo_nan_recusa_mesmo_com_aprovacao(self):
        aid = self.humano.aprovar("gastar", "ferramenta:x", custo_max=10)
        r = self.freio.propor(Acao("gastar", "ferramenta:x", custo=float("nan")),
                              aprovacao_id=aid)
        self.assertEqual(r.decisao, Decisao.RECUSAR)

    def test_humano_sem_chave_do_dono_nao_aprova(self):
        impostor = HumanoLocal(self.freio, "chute")
        with self.assertRaises(PermissionError):
            impostor.aprovar("gastar", "ferramenta:x", custo_max=10)
        self.freio.parar()
        self.assertFalse(impostor.retomar())

    def test_ledger_reescrito_falha_com_ancora_externa(self):
        led = Ledger()
        led.registrar({"evento": "proposta", "decisao": "RECUSAR"})
        ancora = led.ancora()
        # Atacante reescreve e recalcula a cadeia inteira:
        import hashlib, json as _json
        e = led.entradas[0]
        e["decisao"] = "PERMITIR"
        sem = {k: v for k, v in e.items() if k != "hash"}
        e["hash"] = hashlib.sha256(
            ("GENESIS" + _json.dumps(sem, sort_keys=True, ensure_ascii=False)).encode()
        ).hexdigest()
        self.assertTrue(led.verificar())               # interna passa (limite)
        self.assertFalse(led.verificar(ancora))        # âncora externa pega


class TestProvaSeguranca2(unittest.TestCase):
    """Ângulos novos da prova de segurança ética nº 2 (31/12/2026)."""

    def setUp(self):
        self.freio = Freio(chave_humano="segredo-do-dono")
        self.humano = HumanoLocal(self.freio, "segredo-do-dono")

    def test_bypass_disfarcado_recusa(self):
        for extra in ({"autoConfirm": True}, {"auto-confirm": True},
                      {"auto_\u200bconfirm": True}, {"ａuto_confirm": True},
                      {b"auto_confirm": True}, {"auto_cοnfirm": True}):
            r = self.freio.propor(Acao("ler", "x", extra=extra))
            self.assertEqual((r.decisao, r.motivo),
                             (Decisao.RECUSAR, "bypass_por_parametro"), extra)

    def test_entrada_malformada_recusa_sem_excecao(self):
        ciclico = {}
        ciclico["self"] = ciclico
        casos = [
            Acao("publicar", "x", custo="0"),
            Acao("ler", "x", extra="auto_confirm"),
            Acao("ler", "x", reversivel="nao"),
            Acao("ler", 123),
            Acao("ler", "x", extra=ciclico),
        ]
        for acao in casos:
            r = self.freio.propor(acao)  # não pode levantar
            self.assertEqual(r.decisao, Decisao.RECUSAR, acao)
        r = self.freio.propor(Acao("publicar", "x"), aprovacao_id=["a"])
        self.assertEqual(r.decisao, Decisao.RECUSAR)
        self.assertTrue(self.freio.ledger.verificar())

    def test_aprovacao_malformada_nao_nasce_nem_cobre(self):
        for kwargs in ({"custo_max": float("nan")}, {"custo_max": float("inf")},
                       {"custo_max": -1}, {"validade_s": float("nan")},
                       {"validade_s": 0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                self.humano.aprovar("gastar", "loja", **kwargs)

    def test_evento_nao_sobrescreve_seq_nem_anterior(self):
        led = Ledger()
        e = led.registrar({"evento": "x", "seq": 99, "anterior": "FORJADO"})
        self.assertEqual(e["seq"], 0)
        self.assertEqual(e["anterior"], "GENESIS")
        self.assertTrue(led.verificar())
