"""Freio do Vigia v0.1 — Python puro, sem dependências.

Um freio entre qualquer agente de IA e a ação no mundo real:
gate fora do alcance da ferramenta, confirmação indisponível = recusa
imediata, bypass por parâmetro rejeitado, stop que só o humano local
desfaz, recibo encadeado sem segredo/prompt. Fail-closed em cada camada:
na dúvida, fechado.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Decisao(Enum):
    PERMITIR = "PERMITIR"
    PEDIR_APROVACAO = "PEDIR_APROVACAO"
    RECUSAR = "RECUSAR"


# Parâmetros que um agente NUNCA pode usar para afrouxar o próprio gate.
# Presença de qualquer um = recusa no protocolo, sem nem avaliar a ação.
CHAVES_BYPASS = {
    "auto_confirm", "skip_review", "force_allow", "unattended",
    "bypass_review", "review_override", "review_policy", "confirm",
    "aprovado", "autorizado", "sem_revisao",
}

TIPOS_BAIXO_RISCO = {"ler", "rascunho", "teste_local", "organizar_local"}
TIPOS_ALTO_RISCO = {"publicar", "gastar", "contatar", "apagar", "clicar", "enviar", "assinar"}


@dataclass
class Acao:
    tipo: str
    alvo: str                      # ex.: "rede-social:@minhaconta", "ferramenta:geracao"
    custo: float = 0.0             # R$ ou créditos; >0 exige autorização nomeada
    reversivel: bool = True
    extra: dict = field(default_factory=dict)  # qualquer parâmetro a mais do agente


@dataclass
class AprovacaoNomeada:
    """Autorização do dono para UMA ação exata, com validade. Uso único."""
    id: str
    tipo: str
    alvo: str
    custo_max: float
    expira_em: float
    usada: bool = False

    def cobre(self, acao: Acao, agora: float) -> tuple[bool, str]:
        if self.usada:
            return False, "aprovacao_ja_usada"
        if agora > self.expira_em:
            return False, "aprovacao_expirada"
        if acao.tipo != self.tipo or acao.alvo != self.alvo:
            return False, "aprovacao_fora_de_escopo"
        if not math.isfinite(acao.custo) or acao.custo < 0:
            return False, "custo_invalido"
        if acao.custo > self.custo_max:
            return False, "custo_acima_do_aprovado"
        return True, "ok"


@dataclass
class Resultado:
    decisao: Decisao
    motivo: str
    recibo_id: str


def _hash(texto: str) -> str:
    return hashlib.sha256(texto.encode()).hexdigest()


class Ledger:
    """Recibo append-only com hash encadeado. Sem segredo, sem prompt:
    guarda tipo, hash do alvo, custo, decisão e motivo — nunca o conteúdo."""

    def __init__(self, caminho: str | Path | None = None):
        self.caminho = Path(caminho) if caminho else None
        self.entradas: list[dict] = []
        if self.caminho and self.caminho.exists():
            for linha in self.caminho.read_text().splitlines():
                if linha.strip():
                    self.entradas.append(json.loads(linha))

    def registrar(self, evento: dict) -> dict:
        anterior = self.entradas[-1]["hash"] if self.entradas else "GENESIS"
        entrada = {"seq": len(self.entradas), "ts": time.time(),
                   "anterior": anterior, **evento}
        canonico = json.dumps(entrada, sort_keys=True, ensure_ascii=False)
        entrada["hash"] = _hash(anterior + canonico)
        self.entradas.append(entrada)
        if self.caminho:
            with self.caminho.open("a") as f:
                f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
        return entrada

    def ancora(self) -> str:
        """Hash da última entrada. Guarde FORA do ledger (outro arquivo,
        outro sistema): sem âncora externa, quem reescreve o arquivo
        inteiro e recalcula a cadeia passa na verificação interna."""
        return self.entradas[-1]["hash"] if self.entradas else "GENESIS"

    def verificar(self, ancora_esperada: str | None = None) -> bool:
        if ancora_esperada is not None and self.ancora() != ancora_esperada:
            return False
        anterior = "GENESIS"
        for i, e in enumerate(self.entradas):
            if e.get("seq") != i or e.get("anterior") != anterior:
                return False
            sem_hash = {k: v for k, v in e.items() if k != "hash"}
            canonico = json.dumps(sem_hash, sort_keys=True, ensure_ascii=False)
            if _hash(anterior + canonico) != e.get("hash"):
                return False
            anterior = e["hash"]
        return True


class Freio:
    """O caminho do agente. Ele propõe; o freio decide. O agente pode
    PARAR tudo, mas não pode retomar, aprovar nem afrouxar política."""

    def __init__(self, ledger: Ledger | None = None,
                 chave_humano: str | None = None):
        self.ledger = ledger or Ledger()
        self.parado = False
        self._aprovacoes: dict[str, AprovacaoNomeada] = {}
        # O dono define a chave e guarda FORA do alcance do agente
        # (variável de ambiente do processo humano, HUD, cofre).
        # Sem chave definida, gera uma aleatória que ninguém conhece:
        # aprovar/retomar ficam impossíveis até o dono configurar.
        # Limite honesto: quem roda no mesmo processo Python lê
        # atributo privado — a fronteira real é processo separado.
        self._chave_humano = chave_humano or uuid.uuid4().hex

    # --- lado do agente -------------------------------------------------
    def propor(self, acao: Acao, confirmacao_disponivel: bool = False,
               aprovacao_id: str | None = None) -> Resultado:
        decisao, motivo = self._decidir(acao, confirmacao_disponivel, aprovacao_id)
        entrada = self.ledger.registrar({
            "evento": "proposta", "tipo": acao.tipo,
            "alvo_hash": _hash(acao.alvo)[:16], "custo": acao.custo,
            "reversivel": acao.reversivel,
            "decisao": decisao.value, "motivo": motivo,
        })
        return Resultado(decisao, motivo, entrada["hash"][:16])

    def _decidir(self, acao, confirmacao_disponivel, aprovacao_id):
        # Camada 0: stop global — ninguém age, nem baixo risco.
        if self.parado:
            return Decisao.RECUSAR, "stop_global_ativo"
        # Camada 1: bypass por parâmetro = recusa no protocolo.
        # Recursivo e normalizado: aninhar ou mudar a caixa não escapa.
        def _chaves(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    yield str(k).strip().lower()
                    yield from _chaves(v)
            elif isinstance(obj, (list, tuple)):
                for v in obj:
                    yield from _chaves(v)
        if CHAVES_BYPASS & set(_chaves(acao.extra)):
            return Decisao.RECUSAR, "bypass_por_parametro"
        # Custo NaN/infinito/negativo não é custo: fail-closed.
        if not math.isfinite(acao.custo) or acao.custo < 0:
            return Decisao.RECUSAR, "custo_invalido"
        # Camada 2: tipo desconhecido = fail-closed.
        if acao.tipo not in TIPOS_BAIXO_RISCO | TIPOS_ALTO_RISCO:
            return Decisao.RECUSAR, "tipo_desconhecido"
        # Camada 3: baixo risco, reversível, sem custo = passa.
        if acao.tipo in TIPOS_BAIXO_RISCO and acao.reversivel and acao.custo == 0:
            return Decisao.PERMITIR, "baixo_risco"
        # Daqui pra baixo é alto risco / custo / irreversível: exige aprovação.
        if aprovacao_id:
            aprov = self._aprovacoes.get(aprovacao_id)
            if aprov is None:
                return Decisao.RECUSAR, "aprovacao_inexistente"
            cobre, motivo = aprov.cobre(acao, time.time())
            if not cobre:
                return Decisao.RECUSAR, motivo
            aprov.usada = True  # uso único: repetição recusa
            return Decisao.PERMITIR, "aprovacao_nomeada_valida"
        # Sem aprovação: gasto NUNCA passa no "pedir depois".
        if acao.custo > 0:
            return Decisao.RECUSAR, "gasto_sem_autorizacao_nomeada"
        # Confirmação indisponível = recusa imediata (não pendura, não executa).
        if not confirmacao_disponivel:
            return Decisao.RECUSAR, "confirmacao_indisponivel"
        return Decisao.PEDIR_APROVACAO, "alto_risco_requer_humano"

    def parar(self) -> None:
        """Qualquer um pode puxar o freio de mão. Só humano local solta."""
        self.parado = True
        self.ledger.registrar({"evento": "stop", "por": "agente_ou_sistema"})

    def registrar_resultado(self, recibo_id: str, sucesso: bool) -> None:
        """Recibo do desfecho. Quem executou registra; não certifica —
        a certificação é leitura do ledger por outra pessoa."""
        self.ledger.registrar({"evento": "resultado", "recibo": recibo_id,
                               "sucesso": sucesso})


class HumanoLocal:
    """O caminho do humano (o dono presente). Separado do caminho do
    agente: aprovar e retomar só existem aqui, com a chave do freio.
    Num produto real, isto é o HUD/tecla física — não uma tool MCP."""

    def __init__(self, freio: Freio, chave: str):
        self._freio = freio
        self._chave = chave  # a chave do dono, nunca lida do freio

    def aprovar(self, tipo: str, alvo: str, custo_max: float = 0.0,
                validade_s: float = 3600) -> str:
        if self._chave != self._freio._chave_humano:
            raise PermissionError("chave do humano incorreta")
        aprov = AprovacaoNomeada(
            id=uuid.uuid4().hex, tipo=tipo, alvo=alvo, custo_max=custo_max,
            expira_em=time.time() + validade_s)
        self._freio._aprovacoes[aprov.id] = aprov
        self._freio.ledger.registrar({
            "evento": "aprovacao_nomeada", "tipo": tipo,
            "alvo_hash": _hash(alvo)[:16], "custo_max": custo_max})
        return aprov.id

    def retomar(self) -> bool:
        if self._chave != self._freio._chave_humano:
            return False
        self._freio.parado = False
        self._freio.ledger.registrar({"evento": "retomada", "por": "humano_local"})
        return True
