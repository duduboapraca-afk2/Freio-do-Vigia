# O Freio — modelo que a gente usa antes de deixar uma IA mexer em qualquer coisa

Sem enrolação: o modelo simples que a nossa equipe usa pra uma IA não sair clicando, gastando ou apagando coisa sem o dono deixar.

**Honestidade primeiro:** hoje o Freio é um **método/modelo** — a lógica dele foi testada na nossa bancada (tentamos furar e ele segurou), mas não é um programa pronto pra instalar no teu PC. É a regra que você cola no teu jeito de trabalhar com agente, e que vale pra qualquer ferramenta: ChatGPT, Codex, agente que clica na tela, automação, o que for.

A ideia em uma frase: **mão sem cabeça é perigo. Quem decide é você, o freio confere, a mão só executa depois do teu sim.**

---

## As 3 perguntas antes da IA mexer

Antes de qualquer ação que sai do papel — clicar, enviar, publicar, comprar, apagar — o agente tem que responder, por escrito, estas três:

1. **O que ela vai fazer, exatamente?**
   Não vale "vou organizar aí". Vale: "vou apagar estes 3 arquivos", "vou mandar esta mensagem pra esta pessoa", "vou gastar até R$ X nisto". Ação sem nome não passa.
2. **Dá pra desfazer?**
   Se dá pra voltar atrás fácil, o risco é baixo. Se não dá — apagou, enviou, pagou, publicou — o cuidado dobra. O que não tem volta nunca passa no automático.
3. **Quanto custa se errar?**
   Custo não é só dinheiro: é tempo, é vergonha, é cliente perdido, é arquivo que não volta. Se o erro custa caro, quem aprova é você, olhando.

Se alguma resposta vier vaga, a ação **não sai**. Na dúvida, fechado. É assim que o nosso freio funciona: ele prefere barrar uma coisa boa do que deixar passar uma ruim.

---

## A regra do sim nomeado

"Pode fazer" genérico não vale. O sim que vale tem nome, endereço e prazo:

- **O quê:** a ação exata ("publicar este post", "gastar até R$ 20 nesta geração").
- **Onde:** a conta, a pasta, a pessoa exata. Sim pra uma conta não vale pra outra.
- **Até quando / quantas vezes:** vale uma vez, pra aquela ação. Mudou o alvo, mudou o preço, passou o prazo? Precisa de um sim novo.

Isso nasceu de um erro nosso de verdade: um agente gastou limite de ferramenta sem autorização porque entendeu um "cria outro melhor" como "pode gastar". Não era. Desde então: **pedir uma versão nova não é autorização pra gastar.** Quem decide onde o dinheiro e o limite vão é o dono, dizendo "pode gastar" pra aquela ação.

---

## O botão de parar

Toda IA que mexe em coisa tua precisa de um jeito de parar **na hora**, que ela mesma não consiga desfazer:

- Um botão, uma tecla, fechar a janela, tirar a permissão — o que for, desde que **só você** consiga retomar.
- Parar não é aprovar. Depois de parar, nada volta sozinho: só volta quando você mandar, olhando o que aconteceu.
- No nosso teste de bancada foi exatamente isso que segurou: apertamos o parar e a ferramenta não voltou sozinha. Clique fingido de confirmar ela ignorou — só dedo de gente aprovou.

Se a ferramenta que você usa não tem um parar que só você desfaz, ela não está pronta pra mexer em coisa importante.

---

## O recibo: fez, não fez, custou

Agente sério mostra o recibo. Depois de cada tarefa, ele entrega três linhas:

1. **O que executou** — com link, arquivo ou prova que dá pra conferir.
2. **O que não fez** — e por quê. O que ficou faltando não pode ficar escondido.
3. **Quanto custou** — dinheiro, limite, tempo — e quem aprovou o gasto.

Sem recibo, não passou. "Deu certo" sem prova é só a palavra do agente — e agente já disse que deu certo sem ter feito nada. A gente sabe porque já aconteceu aqui.

E uma regra que amarra tudo: **quem executou não certifica o próprio trabalho.** Quem fez mostra o recibo; quem confere é outra pessoa (ou você). 

---

## Checklist de 5 itens — cola antes de deixar um agente clicar em qualquer coisa

Antes de soltar a mão da IA, confere:

- [ ] **1. Ação nomeada?** Sei exatamente o que ela vai fazer, onde, e em quê.
- [ ] **2. Volta atrás?** Se não dá pra desfazer, eu aprovei olhando — não foi no automático.
- [ ] **3. Custo com teto?** Se gasta dinheiro ou limite, tem teto escrito e meu "pode gastar" pra esta ação.
- [ ] **4. Botão de parar na minha mão?** Consigo parar na hora e só eu consigo retomar.
- [ ] **5. Recibo combinado?** Ela vai me mostrar o que fez, o que não fez e quanto custou — com prova.

Faltou um item? Não solta. Resolve o item primeiro.

---

## Como a gente usa aqui (resumo honesto)

A nossa equipe de agentes trabalha com três faixas:

- **Verde:** coisa dentro do combinado, sem gasto e sem risco — eles fazem e registram o recibo.
- **Amarela:** coisa nova — eles deixam pronta e o dono só bate o olho e aprova.
- **Vermelha:** gasto, apagar em massa, mexer em conta, falar com cliente — só com o sim nomeado do dono, uma vez, pra aquela ação.

O resultado prático: o dono para de ser gargalo de clique e continua sendo o único que autoriza o que importa.

---

*Modelo da EQUIPE6, testado na nossa bancada. Método, não milagre: o freio não torna nenhuma IA "segura pra sempre" — ele garante que, quando ela errar, o erro pare antes de virar estrago e deixe recibo pra você conferir.*
