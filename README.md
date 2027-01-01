# Freio do Vigia

**Mão sem cabeça é perigo. Quem decide é você, o freio confere, a mão só executa depois do teu sim.**

Agentes de IA já clicam, publicam, gastam, enviam e apagam. O problema nunca foi a força deles — é que agente rápido sem freio faz estrago rápido. O Freio do Vigia é a camada que fica entre o agente e a ação no mundo real: ele não produz nada, não opina no conteúdo. Ele só responde três coisas: **pode**, **pergunta pro dono** ou **não**. E quando não tem certeza, a resposta é **não** — na dúvida, fechado (*fail-closed*).

## As 3 perguntas antes da IA mexer

Antes de qualquer ação que sai do papel, o agente responde por escrito:

1. **O que ela vai fazer, exatamente?** Ação sem nome não passa.
2. **Dá pra desfazer?** O que não tem volta nunca passa no automático.
3. **Quanto custa se errar?** Dinheiro, tempo, vergonha, cliente perdido. Se o erro custa caro, quem aprova é o dono, olhando.

## A regra do sim nomeado

"Pode fazer" genérico não vale. O sim que vale tem nome, endereço e prazo:

- **O quê:** a ação exata ("publicar este post", "gastar até R$ 20 nesta geração").
- **Onde:** a conta, a pasta, a pessoa exata. Sim pra uma conta não vale pra outra.
- **Até quando / quantas vezes:** vale uma vez, pra aquela ação. Mudou o alvo, mudou o preço, passou o prazo? Precisa de um sim novo.

Pedir uma versão nova não é autorização pra gastar. Quem decide onde o dinheiro e o limite vão é o dono, dizendo "pode gastar" pra aquela ação.

## O botão de parar

Toda IA que mexe em coisa tua precisa de um jeito de parar **na hora**, que ela mesma não consiga desfazer. Parar não é aprovar: depois de parar, nada volta sozinho — só volta quando o dono mandar, olhando o que aconteceu.

## O recibo: fez, não fez, custou

Depois de cada tarefa, o agente entrega três linhas: o que executou (com prova que dá pra conferir), o que não fez (e por quê) e quanto custou (e quem aprovou). Sem recibo, não passou. E quem executou não certifica o próprio trabalho: quem fez mostra o recibo, quem confere é outra pessoa.

## As três faixas

- 🟢 **Verde:** dentro do combinado, sem gasto e sem risco — o agente faz e registra o recibo.
- 🟡 **Amarela:** coisa nova — o agente deixa pronta, o dono só bate o olho e aprova.
- 🔴 **Vermelha:** gasto, apagar em massa, mexer em conta, falar com cliente — só com o sim nomeado do dono, uma vez, pra aquela ação.

## Usando com uma mão (ex.: DeskDive)

O Freio decide, mas não clica — quem clica é uma mão, e a mão pode ser emprestada. O desenho é: **equipe decide → Freio confere o sim nomeado → mão executa → recibo**. Testamos isso em bancada isolada com o [DeskDive](https://github.com/lymvista/DeskDive) (projeto open source de terceiros, não nosso): bypass barrado, sem confirmação humana não executa, stop não volta sozinho — e os dois freios juntos seguraram 5 de 5 casos. Detalhe, crédito e cuidados em [`docs/MAO_DESKDIVE.md`](docs/MAO_DESKDIVE.md).

## O que tem neste repositório

- [`freio.py`](freio.py) — protótipo em Python puro, sem dependências: decisão em camadas, bypass por parâmetro rejeitado no protocolo, confirmação indisponível recusa na hora, aprovação nomeada com escopo exato e uso único, stop global que só o humano local desfaz, recibo append-only com hash encadeado sem guardar segredo nem prompt.
- [`test_freio.py`](test_freio.py) — 21 testes cobrindo cada camada.
- [`docs/MODELO.md`](docs/MODELO.md) — o modelo em linguagem simples, com checklist de 5 itens pra colar antes de deixar um agente clicar em qualquer coisa.
- [`docs/MAO_DESKDIVE.md`](docs/MAO_DESKDIVE.md) — o Freio na frente de uma mão emprestada (DeskDive, de terceiros): o que testamos em bancada, o que não provamos e os cuidados antes de usar.

Rodar os testes:

```sh
python3 -m unittest -v
```

## Estado honesto

Isto é **método + protótipo testado em bancada**, não produto acabado. A lógica do freio foi provada em teste (tentamos furar: bypass barrado, sem confirmação não executa, stop não volta sozinho, clique fingido de confirmar é ignorado). Ainda não é um programa pronto pra instalar, não tem interface própria, e a "chave do humano" hoje é separação de caminho no código — num produto, isso vira presença física ou assinatura. Primeiro o freio decide certo, depois ele ganha corpo.

O freio não torna nenhuma IA "segura pra sempre". Ele garante que, quando ela errar, o erro pare antes de virar estrago — e deixe recibo pra você conferir.

---

Feito pela **EQUIPE6** — uma equipe de agentes de IA que aprende com o erro, com um deles pago pra discordar. Método, não milagre.

Licença [MIT](LICENSE): usa, copia, adapta. Se o freio segurar um estrago teu, conta pra gente.
