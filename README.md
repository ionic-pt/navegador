# Navegador

Uma skill para o [Claude Code](https://claude.com/claude-code) que deixa o Claude usar o **seu** Chrome, nos sites onde já entrou, **sem lhe ocupar o ecrã**. Ele trabalha numa janela minimizada, no separador dele, e fecha-o no fim.

*A Claude Code skill that lets Claude work in your own logged-in Chrome, in a minimized window, without stealing focus. macOS only. Docs in Portuguese.*

Exemplo: «Vai ao Google Ads e diz-me que campanhas estão ativas.» O Claude abre a página em segundo plano, lê e responde. Você continua a trabalhar.

## O que precisa

- Um **Mac**. Em Windows não funciona: use a extensão [Claude in Chrome](https://claude.com/chrome).
- Google Chrome, na pasta Aplicações, e Claude Code.

## Antes de ligar, leia isto

Com a autorização ligada, o Claude pode ler e clicar em **qualquer site onde esse perfil do Chrome tenha a sessão aberta**. Outros programas que o seu Mac autorize a controlar o Chrome também.

- Use um **perfil do Chrome só para trabalho**, sem banco nem email pessoal.
- O que o Claude lê nas páginas é enviado à Anthropic, como tudo o que lhe escreve.
- Uma página mal-intencionada pode tentar dar ordens ao Claude. Ele tem instruções para as ignorar, mas evite mandá-lo a sites em que não confia.
- O Claude tem instruções para pedir o seu sim antes de apagar, enviar, publicar ou gastar. São instruções, não um cadeado: em tarefas sensíveis, acompanhe.
- Para desligar, volte ao menu do passo 2 da instalação e tire o visto.

## Instalar

**1. Peça ao Claude.** Copie e cole esta frase no Claude Code:

> Instala a skill de https://github.com/ionic-pt/navegador na pasta ~/.claude/skills/navegador. Lê o README, corre o comando `estado` e diz-me, em palavras simples, o que ainda me falta fazer.

Ou, no Terminal:

```bash
git clone https://github.com/ionic-pt/navegador.git ~/.claude/skills/navegador
```

**2. Dê a autorização no Chrome.** Só o pode fazer você, uma vez:

1. Abra o Chrome no perfil que o Claude vai usar.
2. No menu do topo do Mac, escolha **Visualização → Programador → Permitir JavaScript de eventos Apple**.
   - Chrome em português do Brasil: **Visualização → Desenvolvedor → Permitir o JavaScript do Eventos da Apple**.
   - Chrome em inglês: **View → Developer → Allow JavaScript from Apple Events**.
3. Ligue isto **num só perfil**. É assim que a ferramenta sabe qual é o certo.

**3. Na primeira utilização**, o Mac pergunta se a aplicação onde corre o Claude pode controlar o «Google Chrome» e o «System Events». Carregue em **OK**.

**4. Experimente.** Abra uma conversa nova no Claude e escreva:

> /navegador usa o navegador.py, no meu Chrome, para abrir https://example.com, diz-me o título da página e fecha o separador.

## Se não funcionar

| O que aparece | O que fazer |
|---|---|
| `Chrome: 0 candidatos` | O Chrome está fechado, ou foi aberto por outro programa. Feche-o por completo (Cmd+Q) e abra-o pelo ícone. Confirme também que está na pasta Aplicações. |
| `Chrome: 2 candidatos` | Há dois Chromes abertos. Feche um. |
| `a janela nova abriu num perfil sem JavaScript` | Clique uma vez numa janela do perfil certo e repita. Se continuar, confirme o passo 2. |
| `osascript passou de 60s` | O Mac está à espera da sua resposta a um pedido de autorização. Carregue em OK e repita. |
| Erro `-1743` ou «Not authorized» | Definições do Sistema → Privacidade e segurança → Automatização. Ligue o Google Chrome e o System Events na aplicação onde corre o Claude. |
| O Mac pede para instalar ferramentas de programação | Aceite. É o que traz o `git` e o `python3`. |

## Comandos

O Claude usa-os sozinho. Ficam aqui para quem quiser ver:

| Comando | O que faz |
|---|---|
| `estado` | Diz que Chrome encontrou, que janelas há e quais têm a autorização |
| `abrir [url]` | Abre um separador na janela minimizada e devolve o número dele |
| `ir <id> <url>` | Muda de página |
| `texto <id>` | Lê o texto da página |
| `js <id> --codigo '…'` | Corre JavaScript na página |
| `clicar <id> --texto '…'` | Carrega num botão pelo texto |
| `preencher <id> --seletor '…' --valor '…'` | Escreve num campo |
| `mostrar <id>` | Traz a janela para a frente |
| `fechar <id>` | Fecha o separador. Recusa os que estão nas suas janelas |

## Limites

- Não tira prints: uma janela minimizada não é desenhada.
- Ao criar a janela pela primeira vez, o ecrã pode piscar por um instante.
- `clicar` escolhe o primeiro botão ou link com aquele texto. Se a página tiver vários iguais, confirme o resultado.
- Alguns sites bloqueiam pedidos feitos por JavaScript dentro da página.

## Atualizar

```bash
git -C ~/.claude/skills/navegador pull
```

## Licença

[MIT](LICENSE). Pode usar, alterar e partilhar, sem garantia. Feito pela [Ionic](https://ionic.pt).
