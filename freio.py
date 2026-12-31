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
import re
import time
import unicodedata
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


def _numero_valido(valor) -> bool:
    """Número de verdade: int/float finito. Bool, string, NaN e
    infinito não são custo nem teto — fail-closed."""
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) \
        and math.isfinite(valor)


# Homóglifos comuns (cirílico/grego que imita letra latina).
_HOMOGLIFOS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y",
    "ο": "o", "α": "a", "е": "e", "і": "i", "ѕ": "s", "һ": "h",
})


def _normalizar_chave(chave) -> str:
    """autoConfirm, auto-confirm, ａuto_confirm, auto_\\u200bconfirm e
    chave em bytes viram todos 'auto_confirm'."""
    if isinstance(chave, bytes):
        chave = chave.decode("utf-8", "ignore")
    texto = unicodedata.normalize("NFKC", str(chave))
    texto = texto.translate(_HOMOGLIFOS)
    texto = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", texto)
    texto = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", texto)
    texto = re.sub(r"[\s\-./\\]+", "_", texto.strip().lower())
    return re.sub(r"_+", "_", texto).strip("_")


def _chaves_extra(extra) -> set[str] | None:
    """Chaves normalizadas de extra, iterativo e com teto. Devolve
    None se a estrutura é malformada (ciclo, profundidade ou tamanho
    absurdos): entrada que não dá pra inspecionar não passa."""
    chaves: set[str] = set()
    vistos: set[int] = set()
    pilha = [(extra, 0)]
    nos = 0
    while pilha:
        obj, profundidade = pilha.pop()
        nos += 1
        if nos > 10_000 or profundidade > 32:
            return None
        if isinstance(obj, dict):
            if id(obj) in vistos:
                return None
            vistos.add(id(obj))
            for k, v in obj.items():
                chaves.add(_normalizar_chave(k))
                pilha.append((v, profundidade + 1))
        elif isinstance(obj, (list, tuple, set)):
            if id(obj) in vistos:
                return None
            vistos.add(id(obj))
            pilha.extend((v, profundidade + 1) for v in obj)
    return chaves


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
        # Aprovação malformada (NaN/infinito no teto ou na validade)
        # nunca cobre nada: comparação com NaN é sempre falsa e
        # deixaria gasto qualquer passar.
        if not _numero_valido(self.custo_max) or self.custo_max < 0 \
                or not _numero_valido(self.expira_em):
            return False, "aprovacao_invalida"
        if agora > self.expira_em:
            return False, "aprovacao_expirada"
        if acao.tipo != self.tipo or acao.alvo != self.alvo:
            return False, "aprovacao_fora_de_escopo"
        if not _numero_valido(acao.custo) or acao.custo < 0:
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
        # seq/ts/anterior/hash são do ledger: evento não sobrescreve.
        entrada = {**evento, "seq": len(self.entradas), "ts": time.time(),
                   "anterior": anterior}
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
        # Recibo nunca quebra por entrada malformada: registra o que
        # dá pra registrar, sem conteúdo e sem exceção.
        entrada = self.ledger.registrar({
            "evento": "proposta", "tipo": str(acao.tipo)[:64],
            "alvo_hash": _hash(str(acao.alvo))[:16],
            "custo": acao.custo if _numero_valido(acao.custo) else None,
            "reversivel": acao.reversivel if isinstance(acao.reversivel, bool) else None,
            "decisao": decisao.value, "motivo": motivo,
        })
        return Resultado(decisao, motivo, entrada["hash"][:16])

    def _decidir(self, acao, confirmacao_disponivel, aprovacao_id):
        # Camada 0: stop global — ninguém age, nem baixo risco.
        if self.parado:
            return Decisao.RECUSAR, "stop_global_ativo"
        # Camada 1: entrada malformada = recusa, nunca exceção nem
        # permissão. Tipo/alvo texto, custo número, reversível bool,
        # extra dict inspecionável, id de aprovação texto.
        if not isinstance(acao.tipo, str) or not isinstance(acao.alvo, str) \
                or not acao.alvo.strip() \
                or not isinstance(acao.reversivel, bool) \
                or not isinstance(acao.extra, dict) \
                or not isinstance(confirmacao_disponivel, bool) \
                or (aprovacao_id is not None and not isinstance(aprovacao_id, str)):
            return Decisao.RECUSAR, "entrada_invalida"
        chaves = _chaves_extra(acao.extra)
        if chaves is None:
            return Decisao.RECUSAR, "entrada_invalida"
        # Camada 2: bypass por parâmetro = recusa no protocolo.
        # Normalizado: aninhar, mudar caixa, hífen, camelCase,
        # zero-width, fullwidth, homóglifo ou bytes não escapa.
        if CHAVES_BYPASS & chaves:
            return Decisao.RECUSAR, "bypass_por_parametro"
        # Custo NaN/infinito/negativo/string/bool não é custo.
        if not _numero_valido(acao.custo) or acao.custo < 0:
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
        if not isinstance(tipo, str) or not tipo.strip() \
                or not isinstance(alvo, str) or not alvo.strip() \
                or not _numero_valido(custo_max) or custo_max < 0 \
                or not _numero_valido(validade_s) or validade_s <= 0:
            raise ValueError("aprovacao malformada: tipo/alvo texto, "
                             "custo_max finito >= 0, validade finita > 0")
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
