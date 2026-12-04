# oscillama — talhr · arte de lançamento

Peças animadas para o lançamento do EP **talhr**, de **oscillama** (Felipe Couto), em **26.11** nas plataformas digitais.

## Para postar

**Semana anterior: a capa animada, com a data.** Um post de feed, 4:5 (1080×1350):

- `arte/animacoes/00_post_semana_capa_3d.mp4`

**Dia do lançamento (26.11).** Um carrossel em 1:1 (1080×1080), na proporção da capa do EP, nesta ordem:

1. a capa do EP: `oscillama talhr capa.png`, o arquivo original da Taís Monteiro
2. `arte/animacoes/02_contracapa_1x1_3d.mp4`
3. `arte/animacoes/03_ficha_1x1_3d.mp4`
4. `arte/animacoes/04_agradecimentos_1x1_3d.mp4`

Os vídeos têm 12 fps e 10 s em loop. Também estão na pasta:

- `*_3d.mp4`: masters em qualidade máxima. Use estes para postar: o Instagram recomprime todo vídeo, e quanto melhor a origem, melhor o resultado.
- `*_instagram.mp4`: a mesma coisa com mais compressão, para quando o upload estiver lento ou para mandar por mensagem.
- `*.gif`: só pré-visualização, em resolução reduzida.

As versões estáticas estão em `arte/estaticas/`. As versões anteriores em 4:5 do carrossel (`01_capa_3d`, `02_contracapa_3d`, `03_ficha_3d`, `04_agradecimentos_3d`) e a arte de lançamento de 20 s (`00_lancamento_3d`) continuam na pasta como alternativas.

## Logos animadas

Em `arte/logos/` ficam as logos da capa do EP, animadas e com fundo transparente, para usar avulsas (stories, vídeos, edições):

- **talhr:** o braço do “r” estica (time-stretch) e volta inteiro.
- **oscillama:** o mesmo gesto, na perna direita do último “a”.

O gesto tem ritmo de sample: um estiramento longo que dispara, gagueja (como scrub de áudio) e volta num tranco, um segundo mais curto e uma piscada. O rastro ondula como forma de onda e se quebra em grãos (falhas, linhas que piscam, pedaços que se descolam). Loops de 5 s. A versão anterior, com o gesto simples, sai com a opção `suave`.

Cada uma vem em duas cores: `offwhite` (o das peças) e `original` (a cor da capa: vermelho no “talhr”, azul no “oscillama”). Todas em 1920×1080, 12 fps, com obturador lento.

| Arquivo | Para quê |
|---|---|
| `*.mov` | ProRes 4444 com transparência: Premiere, After Effects, DaVinci, Final Cut |
| `*.webm` | VP9 com transparência: web |
| `*.gif` | transparente, em resolução menor: prévia e uso rápido |
| `*_fundo-preto.mp4` | sobre preto, para apps sem transparência (CapCut, Instagram): usar em modo “tela” (screen) |
| `*.png` | estático, transparente |

As logos foram extraídas de novo da capa em 4× (`assets/logo_talhr_alpha.png` e `assets/logo_oscillama_alpha.png`). Para regerar:

```bash
python3 scripts/logos.py arte/logos
```

## Conceito

O EP usa síntese e samples processados em sampler granular: o som é desmontado e remontado. A arte trata o texto como som.

- **Arte de lançamento (foto 11).** Uma edição com cortes. De 0 a 1 s aparece o ombro do Felipe em detalhe; de 1 a 2 s, o rosto cortado ao meio pela borda direita; aos 2 s, corta para a imagem inteira. Cada corte é marcado por 2 quadros de glitch. Na imagem inteira, as camadas se resolvem do fundo para a frente: o fundo sai do desfoque, a distorção líquida da própria foto recua sobre o Felipe até a região original, e as tiras de glitch somem. Um dolly (efeito vertigo) segue até o fim, com o fundo se aproximando e o Felipe se afastando. Aos 4 s o texto entra, fixo e centralizado (“talhr” → “26.11” → plataformas), e fica legível até os 20 s.
- **Capa (foto 15).** O lettering “talhr” vem da capa do EP. O braço do “r” estica até a borda, como um time-stretch, e volta inteiro. Ele atravessa a linha do tempo *passado · presente · futuro*. O olho do Felipe faz o mesmo gesto, e as linhas do olho também escorregam, desfigurando-o. Os dois se alternam com sobreposição: o “r” estica de 0 a 6 s e o olho de 4,5 a 10,5 s (com a volta do loop), então um já começa enquanto o outro ainda está voltando. Com um zoom de 15%, o olho fica na linha do terço superior.
- **Contracapa (foto 01).** O rastro do “r” atravessa da capa para a contracapa, na mesma altura e no mesmo instante. O efeito *esticar* age só no fundo. A fileira de olhos vermelhos vira um sequenciador: os olhos acendem um por vez num padrão rítmico, como os passos de uma bateria eletrônica.
- **Ficha técnica (foto 11, sem rosto).** O recorte mostra só as ondas de distorção da foto, como um sinal de áudio.
- **Agradecimentos (foto 09, sem rosto).** Um recorte abstrato da foto, um gradiente de vermelho para magenta com luz entrando pela direita.
- **3D.** Quando há figura, a imagem é separada em três camadas (fundo, figura e texto). Na ficha e nos agradecimentos, que não têm figura, a profundidade vem da luz. Uma câmera faz uma órbita lenta de 20×10 px com obturador lento (slow shutter); na contracapa, a órbita é 15% menor (17×8,5 px). Nos cards de texto longo, o texto fica quase parado.

### Textos

Arte de lançamento: oscillama · talhr · 26.11 · em todas as plataformas digitais (data em Instrument Serif)

Capa (post da semana anterior): oscillama · 26.11 │ lançamento em todas as / plataformas digitais · ambient / idm / house / techno · laboratório de criação sonora

Contracapa:

> “talhr” parte de uma expressão informal e popular, funcionando como uma resposta que habita passado, presente e futuro.
>
> no intervalo entre osciladores e samples, o primeiro registro do laboratório sonoro de oscillama cria forma.

Ficha técnica e agradecimentos: os textos do Felipe (`FICHA TÉCNICA + Agradecimentos.docx`), em minúsculas.

## Estrutura

```
arte/animacoes/     vídeos finais (master, instagram, gif)
arte/estaticas/     quadros estáticos de cada peça
assets/             lettering extraído da capa + máscaras de recorte (fotos 15, 01, 10 e 11)
fontes/             JetBrains Mono e Instrument Serif (licença OFL)
scripts/            geradores da arte final
scripts/exploracoes/  estudos anteriores (granular, órbita, onda, estrobo, anúncio com a foto 10...)
```

## Regerar

Requisitos: Python 3, `numpy`, `pillow`, `opencv-python-headless` e `ffmpeg`. Rode os comandos da raiz do repositório.

Animações:

```bash
python3 scripts/lancamento.py arte/animacoes/00_lancamento E dur=20 luz=nenhuma
```

```bash
python3 scripts/capa.py 15.png assets/mascara_15.png assets/lettering_talhr.png arte/animacoes/00_post_semana_capa_3d 3d olho=esticar
```

```bash
python3 scripts/contracapa_3d.py 01.png assets/mascara_01.png assets/lettering_talhr.png arte/animacoes/02_contracapa_3d
```

```bash
python3 scripts/ficha.py arte/animacoes/03_ficha_3d onda 3d
```

Carrossel em 1:1 (acrescente `quadrado`):

```bash
python3 scripts/contracapa_3d.py 01.png assets/mascara_01.png assets/lettering_talhr.png arte/animacoes/02_contracapa_1x1_3d quadrado
```

```bash
python3 scripts/ficha.py arte/animacoes/03_ficha_1x1_3d onda 3d quadrado
```

```bash
python3 scripts/agradecimentos.py arte/animacoes/04_agradecimentos_1x1_3d magenta 3d quadrado
```

```bash
python3 scripts/agradecimentos.py arte/animacoes/04_agradecimentos_3d magenta 3d
```

Estáticas:

```bash
python3 scripts/lancamento.py arte/estaticas/lancamento E still dur=20 luz=nenhuma t=12
```

```bash
python3 scripts/capa.py 15.png assets/mascara_15.png assets/lettering_talhr.png arte/estaticas/capa still olho=esticar
```

```bash
python3 scripts/contracapa_estatica.py 01.png assets/mascara_01.png assets/lettering_talhr.png arte/estaticas/contracapa esticar
```

```bash
python3 scripts/ficha.py arte/estaticas/ficha onda
```

```bash
python3 scripts/agradecimentos.py arte/estaticas/agradecimentos magenta
```

A ficha e os agradecimentos já geram a versão leve. O script da arte de lançamento grava `00_lancamento_E.*`; renomeie para `00_lancamento_3d.*`. Para gerar a versão leve da capa, da contracapa ou da arte de lançamento:

```bash
ffmpeg -i arte/animacoes/01_capa_3d.mp4 -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart arte/animacoes/01_capa_3d_instagram.mp4
```

Os parâmetros principais ficam no topo de cada script: `ZOOM`, `CAM`, `DEPTH`, `CUT`, `EYE_*` e `INT` (intensidade do fundo da contracapa). A capa ainda aceita a opção `luzes` (as luzes do fundo falhando), testada e deixada de fora da versão final. `scripts/lancamento.py` guarda as outras propostas testadas para a arte de lançamento (A, B, C, D, câmeras `cam=` e luzes `luz=`).

As máscaras em `assets/` foram geradas com `rembg` (modelo `u2net_human_seg`). Os scripts em `scripts/exploracoes/` são rascunhos e ainda usam caminhos da sessão em que foram criados.

## Créditos

Música: Felipe Couto. Capa do EP, fotografia, vídeo, design e direção de imagem: Taís Monteiro. Luz: Samuel Carvalho, com assistência de Marianne Bonfim. Arte de lançamento: Théo Fonseca.
