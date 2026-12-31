# Usando o Freio com uma mão emprestada (ex.: DeskDive)

O Freio decide. Ele não clica. Quem clica é uma **mão** — e a mão pode ser
emprestada. Este documento mostra como o Freio entra na frente de uma mão de
terceiros, usando como exemplo o **DeskDive**, que a gente testou em bancada.

## Crédito, primeiro

O [DeskDive](https://github.com/lymvista/DeskDive) é um projeto open source de
terceiros (licença MIT OR Apache-2.0), **não é nosso**. Ele dá "olhos e mãos"
no desktop a um modelo de IA ou agente: vê a tela, clica, digita, rola — e
conversa com agentes via MCP. O mérito da mão e do freio interno dele é dos
autores dele. O que é nosso aqui é a **camada de decisão na frente**: o Freio
deste repositório. Nenhum código do DeskDive foi copiado pra cá.

## O desenho: cabeça, freio, mão, recibo

```
equipe/agente decide o que fazer
        ↓
FREIO confere: tem sim nomeado pra esta ação exata?
   não tem → recusa, nem encaminha
   tem     → libera uma vez, consome a aprovação
        ↓
MÃO (DeskDive ou outra) executa — com o freio interno dela também
        ↓
RECIBO: fez / não fez / custou, com hash encadeado
```

São **dois freios independentes**: aprovação da equipe não força a mão, e a
mão sem humano presente não executa nem com aprovação. Se um falhar, o outro
segura. É esse o ponto: mão emprestada sem perder a cabeça.

## O que a gente testou (bancada isolada, 31/12/2026)

Testamos o DeskDive v0.5.2 (release oficial, checksum conferido) numa bancada
isolada: sem rede, sem nenhuma chave de provedor, tela virtual descartável,
nada instalado em máquina de verdade. Resumo honesto do que foi provado:

1. **Bypass barrado no protocolo.** Mandar parâmetros tipo `auto_confirm`,
   `skip_review` ou `force_allow` pela chamada do agente voltou erro na hora.
   Quem executa não aprova o próprio trabalho — nem pedindo com jeitinho.
2. **Sem confirmação humana, não executa.** Sem a janelinha de confirmação
   presente, clique e tecla de apagar voltaram recusados (`executed: false`).
   Não pendurou esperando aprovação impossível: recusou na hora.
3. **Stop mata, retomar não ressuscita.** Depois do comando de parar, a sessão
   terminou e não houve auto-liberação. Parar não é aprovar.

E a prova dos dois freios juntos — Freio deste repo ligado na frente da mão,
na mesma bancada isolada, **5 de 5 casos como desenhado**:

| Caso | Freio | Mão |
|---|---|---|
| Ler status (baixo risco) | permitiu | executou |
| Clique sem aprovação | recusou, nem encaminhou | — |
| Clique tentando pular confirmação | recusou (bypass) | — |
| Clique com sim nomeado | permitiu, consumiu a aprovação | **recusou mesmo assim** (sem humano presente) |
| Repetir a mesma aprovação | recusou (já usada) | — |

O quarto caso é o mais importante: os gates não se anulam, se somam.

**O que NÃO foi provado:** o clique feliz — humano aprovando na janelinha e a
ação executando de verdade — e o stop físico (mexer o mouse pra pausar). Sem
isso, a mão não sai da bancada pra máquina de ninguém. A gente não finge prova
que não fez.

## Cuidados antes de usar qualquer mão emprestada

- **Projeto novo, sem auditoria.** Na época do teste o DeskDive tinha cerca de
  duas semanas de vida e o próprio documento de segurança dele diz que não
  houve auditoria independente. Gate que segurou na bancada não é certificado.
- **Binário sem assinatura.** Os binários de macOS/Windows não tinham
  assinatura de produção (só checksum). Confira o checksum da release oficial
  antes de abrir qualquer coisa — e saiba que o sistema vai reclamar, com
  razão.
- **Screenshot pode sair da máquina.** Com provedor de IA na nuvem, foto da
  tela, comandos e áudio vão pro provedor que você configurar. Com modelo
  local (ex.: Ollama na própria máquina) ou sem provedor, nada sai. Nunca
  deixe banco, senha ou documento na tela com provedor nuvem ligado.
- **Piloto cercado, humano presente.** Primeiro uso só com o dono do lado,
  tarefa pequena e descartável, fronteira escrita antes (quais apps, quais
  contas, quais ações a mão pode tocar), botão de parar visível, modo padrão
  sempre — nada de modo "sem supervisão". Comprar, apagar, mandar mensagem
  pra cliente e mexer em conta ficam fora do piloto.
- **Recibo sempre.** Cada tarefa termina com fez / não fez / custou. Ação fora
  da fronteira ou recibo faltando = desliga a mão e volta pra bancada.

## Resumindo

Ferramenta de mão é mão: rápida, sem memória, sem saber se devia. O Freio é a
cabeça que confere o sim antes, e o recibo que prova depois. Use a mão que
quiser — emprestada hoje, própria amanhã — mas nunca sem freio na frente.
