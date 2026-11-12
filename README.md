# oscillama — talhr · arte de lançamento

Carrossel animado para o lançamento do EP **talhr**, de **oscillama** (Felipe Couto), em **26.11** nas plataformas digitais.

## Para postar

Carrossel com dois vídeos, nesta ordem:

1. `arte/animacoes/01_capa_3d_instagram.mp4`
2. `arte/animacoes/02_contracapa_3d_instagram.mp4`

Os dois têm 1080×1350 (4:5), 12 fps, 10 s em loop. Também estão na pasta:

- `*_3d.mp4`: masters em qualidade máxima.
- `*.gif`: só pré-visualização, em resolução reduzida.

As versões estáticas estão em `arte/estaticas/`.

## Conceito

O EP usa síntese e samples processados em sampler granular: o som é desmontado e remontado. A arte trata o texto como som.

- **Capa (foto 15).** O lettering “talhr” vem da capa do EP. O braço do “r” estica até a borda, como um time-stretch, e volta inteiro. Ele atravessa a linha do tempo *passado · presente · futuro*. O olho do Felipe faz o mesmo gesto, alternando com o “r”: o “r” estica de 0 a 5 s e o olho de 5 a 10 s. Com um zoom de 15%, o olho fica na linha do terço superior.
- **Contracapa (foto 01).** O rastro do “r” atravessa da capa para a contracapa, na mesma altura e no mesmo instante. O efeito *esticar* age só no fundo; a figura e a fileira de olhos ficam intactas.
- **3D.** A imagem é separada em três camadas (fundo, figura e texto), e uma câmera faz uma órbita lenta de 20×10 px com obturador lento (slow shutter). A órbita é igual nos dois cards.

### Textos

Capa: oscillama · passado / presente / futuro · 26.11 │ lançamento em todas as plataformas digitais · ambient / idm / house / techno · laboratório de criação sonora

Contracapa:

> “talhr” parte de uma expressão informal e popular, funcionando como uma resposta que habita passado, presente e futuro.
>
> no intervalo entre osciladores e samples recompostos em grãos, o ep toma forma: o primeiro registro do laboratório sonoro de oscillama.
>
> em 26.11, talhr chega ao presente.

## Estrutura

```
arte/animacoes/     vídeos finais (instagram, master, gif)
arte/estaticas/     quadros estáticos (repouso, r esticado, olho esticado; contracapa)
assets/             lettering extraído da capa + máscaras de recorte (fotos 15 e 01)
fontes/             JetBrains Mono (licença OFL)
scripts/            geradores da arte final
scripts/exploracoes/  estudos anteriores (granular, órbita, onda, estrobo...)
```

## Regerar

Requisitos: Python 3, `numpy`, `pillow`, `opencv-python-headless` e `ffmpeg`. Rode os comandos da raiz do repositório:

```bash
python3 scripts/capa.py 15.png assets/mascara_15.png assets/lettering_talhr.png arte/animacoes/01_capa_3d 3d olho=esticar
```

```bash
python3 scripts/contracapa_3d.py 01.png assets/mascara_01.png assets/lettering_talhr.png arte/animacoes/02_contracapa_3d
```

```bash
python3 scripts/capa.py 15.png assets/mascara_15.png assets/lettering_talhr.png arte/estaticas/capa still olho=esticar
```

```bash
python3 scripts/contracapa_estatica.py 01.png assets/mascara_01.png assets/lettering_talhr.png arte/estaticas/contracapa esticar
```

Para gerar a versão leve de um vídeo:

```bash
ffmpeg -i arte/animacoes/01_capa_3d.mp4 -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart arte/animacoes/01_capa_3d_instagram.mp4
```

Os parâmetros principais ficam no topo de cada script: `ZOOM`, `CAM`, `DEPTH`, `CUT`, `EYE_*` e `INT` (intensidade do fundo da contracapa).

As máscaras em `assets/` foram geradas com `rembg` (modelo `u2net_human_seg`). Os scripts em `scripts/exploracoes/` são rascunhos e ainda usam caminhos da sessão em que foram criados.

## Créditos

Música: Felipe Couto. Capa do EP, fotografia, vídeo, design e direção de imagem: Taís Monteiro. Luz: Samuel Carvalho, com assistência de Marianne Bonfim. Arte deste post: Théo.
