# oscillama — talhr · arte de lançamento

Peças animadas para o lançamento do EP **talhr**, de **oscillama** (Felipe Couto), em **26.11** nas plataformas digitais.

## Para postar

**Semana anterior: anúncio da data.** Um post de feed:

- `arte/animacoes/00_anuncio_3d.mp4`

**Dia do lançamento (26.11).** Um carrossel com quatro vídeos, nesta ordem:

1. `arte/animacoes/01_capa_3d.mp4`
2. `arte/animacoes/02_contracapa_3d.mp4`
3. `arte/animacoes/03_ficha_3d.mp4`
4. `arte/animacoes/04_agradecimentos_3d.mp4`

Todos têm 1080×1350 (4:5), 12 fps, 10 s em loop. Também estão na pasta:

- `*_3d.mp4`: masters em qualidade máxima. Use estes para postar: o Instagram recomprime todo vídeo, e quanto melhor a origem, melhor o resultado.
- `*_instagram.mp4`: a mesma coisa com mais compressão, para quando o upload estiver lento ou para mandar por mensagem.
- `*.gif`: só pré-visualização, em resolução reduzida.

As versões estáticas estão em `arte/estaticas/`.

## Conceito

O EP usa síntese e samples processados em sampler granular: o som é desmontado e remontado. A arte trata o texto como som.

- **Anúncio (foto 10).** O braço do “r” de “talhr” estica até alcançar a data: o tempo até o lançamento.
- **Capa (foto 15).** O lettering “talhr” vem da capa do EP. O braço do “r” estica até a borda, como um time-stretch, e volta inteiro. Ele atravessa a linha do tempo *passado · presente · futuro*. O olho do Felipe faz o mesmo gesto, e as linhas do olho também escorregam, desfigurando-o. Os dois se alternam com sobreposição: o “r” estica de 0 a 6 s e o olho de 4,5 a 10,5 s (com a volta do loop), então um já começa enquanto o outro ainda está voltando. Com um zoom de 15%, o olho fica na linha do terço superior.
- **Contracapa (foto 01).** O rastro do “r” atravessa da capa para a contracapa, na mesma altura e no mesmo instante. O efeito *esticar* age só no fundo. A fileira de olhos vermelhos vira um sequenciador: os olhos acendem um por vez num padrão rítmico, como os passos de uma bateria eletrônica.
- **Ficha técnica (foto 11, sem rosto).** O recorte mostra só as ondas de distorção da foto, como um sinal de áudio.
- **Agradecimentos (foto 09, sem rosto).** Um recorte abstrato da foto, um gradiente de vermelho para magenta com luz entrando pela direita.
- **3D.** Quando há figura, a imagem é separada em três camadas (fundo, figura e texto). Na ficha e nos agradecimentos, que não têm figura, a profundidade vem da luz. Uma câmera faz uma órbita lenta de 20×10 px com obturador lento (slow shutter); na contracapa, a órbita é 15% menor (17×8,5 px). Nos cards de texto longo, o texto fica quase parado.

### Textos

Anúncio: oscillama · novo ep · talhr · 26.11 · em todas as plataformas digitais

Capa: oscillama · passado / presente / futuro · disponível em todas as plataformas digitais · ambient / idm / house / techno · laboratório de criação sonora

Contracapa:

> “talhr” parte de uma expressão informal e popular, funcionando como uma resposta que habita passado, presente e futuro.
>
> no intervalo entre osciladores e samples, o primeiro registro do laboratório sonoro de oscillama cria forma.

Ficha técnica e agradecimentos: os textos do Felipe (`FICHA TÉCNICA + Agradecimentos.docx`), em minúsculas.

## Estrutura

```
arte/animacoes/     vídeos finais (master, instagram, gif)
arte/estaticas/     quadros estáticos de cada peça
assets/             lettering extraído da capa + máscaras de recorte (fotos 15, 01 e 10)
fontes/             JetBrains Mono (licença OFL)
scripts/            geradores da arte final
scripts/exploracoes/  estudos anteriores (granular, órbita, onda, estrobo...)
```

## Regerar

Requisitos: Python 3, `numpy`, `pillow`, `opencv-python-headless` e `ffmpeg`. Rode os comandos da raiz do repositório.

Animações:

```bash
python3 scripts/anuncio.py arte/animacoes/00_anuncio_3d 3d
```

```bash
python3 scripts/capa.py 15.png assets/mascara_15.png assets/lettering_talhr.png arte/animacoes/01_capa_3d 3d olho=esticar
```

```bash
python3 scripts/contracapa_3d.py 01.png assets/mascara_01.png assets/lettering_talhr.png arte/animacoes/02_contracapa_3d
```

```bash
python3 scripts/ficha.py arte/animacoes/03_ficha_3d onda 3d
```

```bash
python3 scripts/agradecimentos.py arte/animacoes/04_agradecimentos_3d magenta 3d
```

Estáticas:

```bash
python3 scripts/anuncio.py arte/estaticas/anuncio still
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

O anúncio, a ficha e os agradecimentos já geram a versão leve. Para gerar a da capa ou da contracapa:

```bash
ffmpeg -i arte/animacoes/01_capa_3d.mp4 -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart arte/animacoes/01_capa_3d_instagram.mp4
```

Os parâmetros principais ficam no topo de cada script: `ZOOM`, `CAM`, `DEPTH`, `CUT`, `EYE_*` e `INT` (intensidade do fundo da contracapa). A capa ainda aceita a opção `luzes` (as luzes do fundo falhando), testada e deixada de fora da versão final.

As máscaras em `assets/` foram geradas com `rembg` (modelo `u2net_human_seg`). Os scripts em `scripts/exploracoes/` são rascunhos e ainda usam caminhos da sessão em que foram criados.

## Créditos

Música: Felipe Couto. Capa do EP, fotografia, vídeo, design e direção de imagem: Taís Monteiro. Luz: Samuel Carvalho, com assistência de Marianne Bonfim. Arte de lançamento: Théo Fonseca.
