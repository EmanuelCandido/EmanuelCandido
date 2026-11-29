# DESIGN.md · Perfil do GitHub de Emanuel Cândido

> Se este arquivo e o código discordarem, vale o código até o dono decidir. Anote o conflito em Perguntas em aberto.
> A identidade vem do portfólio (`EmanuelCandido/Portifolio`, arquivo `DESIGN.md`). Quando o portfólio mudar, este arquivo segue.

## Produto
README do perfil em github.com/EmanuelCandido. Lido no computador (recrutador que chegou pelo currículo, pelo
LinkedIn ou pelo portfólio) e no celular, inclusive no app do GitHub. Função principal: em poucos segundos,
mostrar o que ele faz (backend com Java e Spring Boot), provar com projetos funcionando e levar ao contato.

## Público e voz
Recrutadores e empresas, para vaga de estágio ou júnior com foco em backend. Tom profissional, primeira pessoa,
frases curtas, fatos no lugar de adjetivos. Português do Brasil.

## Clima
Palavras: sóbrio, profissional, cuidadoso (estúdio escuro), igual ao portfólio.
Nunca parecer: template de perfil de dev (texto digitando, contadores de visita, troféus, barras de habilidade em %),
neon ou gamer (brilhos coloridos, roxo e ciano), currículo em texto puro (seco, sem cuidado visual).

## Marca
Mesma do portfólio. Sem logo; assinatura "emanuel(dev)" no cordão do crachá.
Cores (tokens do portfólio, `css/style.css` › `:root`): fundo `#0a0a0a`, painéis `#161616` e `#1c1c1c`,
linhas `rgba(255,255,255,.06 / .12 / .28)`, texto `#f2f2f2`, `#a3a3a3` e `#8c8c8c`; sem cor de destaque.
Fontes: Archivo variável (títulos largos, eixo `wdth` 112%) e Fragment Mono (rótulos).
Objetos físicos como linguagem: o crachá com cordão segurado por uma mão, sobre a grade fina.
Imagens reaproveitadas do portfólio (`assets/images/lanyard-*`, `emanuel-recorte.webp`, `assets/projects/*`).
Imagem nova só pelo Codex (`gpt-6.2-sol`, raciocínio `max`).
Fonte do design system: `EmanuelCandido/Portifolio` › `css/style.css`.

## Referências
- O próprio portfólio (emanuelcandido.github.io/Portifolio): pegar o crachá balançando na mão, a grade fina, o título
  em dois tons (branco e cinza) e os vídeos curtos dos projetos; evitar copiar a página inteira, porque o README
  é uma coluna só, sem menu.

## Restrições
README do GitHub: sem JavaScript e sem CSS próprio. Animação só dentro de SVG (CSS `@keyframes`) ou em GIF/WebP animado.
Um SVG usado como imagem não carrega nada de fora: fontes e imagens vão embutidas em base64.
Largura útil de cerca de 830 px no computador e 340 px no celular.
O GitHub tem tema claro e escuro; as peças escuras aparecem como um painel com cantos arredondados nos dois (assumido).
`prefers-reduced-motion` respeitado dentro do SVG. Toda imagem com `alt`.

## Registro de decisões
- 2026-11-29 — Texto do README enxugado (537 para 196 palavras visíveis), ClinicCase em destaque e detalhes em `<details>` — o visitante quer o resumo, não o currículo.
- 2026-11-29 — Bio da barra lateral mantida como está — decisão do dono.
- 2026-11-29 — Identidade igual à do portfólio — perfil e site devem parecer da mesma pessoa.
- 2026-11-29 — Sem texto digitando no banner — é o clichê de perfil de dev que o portfólio proíbe; a animação é o crachá balançando.
- 2026-11-29 — Banner é um SVG com o crachá do portfólio (mão, cordão, presilha e cartão) balançando e o título "Backend com Java e Spring Boot." em dois tons — mesma cena da seção Sobre do site; gerado por `tools/banner/gen_banner.py` com as imagens e fontes do portfólio embutidas.
- 2026-11-29 — O título do topo saiu do texto do README e ficou só no banner (com `alt`) — o mesmo título duas vezes seguidas.
- 2026-11-29 — Projetos em painéis escuros 16:10 com grade fina, iguais ao banner, em WebP animado; ClinicCase em painel largo com o "antes e depois" (formulário e caso gerado) — mostra o trabalho funcionando; gerados por `tools/projetos/gen_projetos.py`.
- 2026-11-29 — Grade de 2 colunas em tabela — no computador é onde o recrutador olha; no celular as colunas ficam estreitas, e isso foi aceito.
- 2026-11-29 — LocalDrop sem vídeo: capturas que se fundem; MyVitory com imagem parada — só existem capturas desses projetos.
- 2026-11-29 — NOMA no lugar do Porta a Porta na grade, com o vídeo do portfólio — decisão do dono.
- 2026-11-29 — Toda animação tem versão parada em `<picture>` com `prefers-reduced-motion` — o GitHub mantém o `<picture>` e respeita o ajuste do sistema.
- 2026-11-29 — Os cartões do profile-summary-cards saíram; entrou um painel de atividade próprio (`assets/atividade.svg`): contribuições no último ano, dias ativos, maior sequência e colunas por mês, com o mês atual em branco — os cartões cortavam o nome, destacavam números fracos e vinham em inglês.
- 2026-11-29 — Sem gráfico de linguagens — decisão do dono: medido em bytes, o Java aparece em 3º e contradiz o banner; os ícones de Ferramentas já mostram a stack.
- 2026-11-29 — Sem calendário de contribuições no README — o perfil do GitHub já mostra o dele logo abaixo.
- 2026-11-29 — Painel atualizado toda segunda pelo workflow `atividade.yml` (antes era um commit de robô por dia); no celular o SVG troca para rótulos maiores e mais curtos por media query interna.

## Perguntas em aberto
- Painel escuro também no tema claro do GitHub (assumido), ou uma versão clara do banner?
