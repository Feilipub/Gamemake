# Geração 2 do MagoPixel: motor 8 "PORTAL DO MAGO"

Este é um formato novo, separado de tudo o que já existia: nada da geração 1 foi alterado ou renderizado de novo.
O Mago viaja dentro da **Bolha do Portal** (esfera de vidro com uma runa mágica no piso) por lugares extremos, e cada parada é um fato.
São viagens narradas em tela cheia, com 57 a 64 s cada.

| Arquivo | O que faz |
|---|---|
| `jornada.py` | Motor visual e mixagem (detalhes abaixo). |
| `trilha.py` | Compositor de trilhas **originais**: cada nota é sintetizada aqui (detalhes abaixo). |
| `sons2.py` | Sound design novo, todo sintetizado (detalhes abaixo). |
| `dub2.py` | Dublagem Chatterbox com conferência por reconhecimento de voz e dicionário de pronúncia por roteiro (`SAY`). |
| `capa.py` | Capa a partir de um quadro real do motor. |
| `portal_*.py` | Roteiros. Cada fala carrega `v` (profundidade ou altitude alcançada), `cap` (legenda com números), `obj` (objeto da parada) e `img` (foto real). |

### `jornada.py`
- **Mundo em camadas com parallax:** fundo distante, meio, objetos e partículas próximas desfocadas.
- **Luz e paleta que mudam com o lugar:**
  - mar: raios de sol que somem, escuridão, faróis da bolha e bioluminescência;
  - céu: azul que escurece até as estrelas, sol e curvatura da Terra;
  - subsolo: rocha que esquenta até o brilho do núcleo, com distorção de calor.
- **Física da bolha:**
  - atrasa ao acelerar e passa do ponto ao frear (mola);
  - balança na corrente e achata na chegada;
  - solta bolhas de ar, chama de propulsão ou broca com faíscas, conforme o mundo.
- **O Mago:** é o mesmo boneco do podcast, recortado por "difference matting" (renderizado sobre duas cores-chave), com gestos, boca pela voz com histerese e piscadas.
- **Câmera e efeitos:**
  - abertura com portal girando e encerramento com o portal fechando;
  - empurrão lento em cada fala, pancada e tremor na chegada;
  - linhas de velocidade e bokeh em primeiro plano;
  - bloom, vinheta e correção de cor.
- **Interface:** contador gigante de profundidade ou altitude, régua lateral com as paradas e legendas palavra a palavra com números em destaque.
- **Mixagem:**
  - voz tratada;
  - trilha 15 dB abaixo da fala, com ducking e recorte de médios;
  - ambiência 24 dB abaixo da fala;
  - limitador e loudness em 2 passagens (-14 LUFS).

### `trilha.py`
- Três estilos:
  - `abismo`: ré menor, escuro, com shaker;
  - `orbita`: dó lídio, synthwave com bateria;
  - `magma`: mi frígio, tambores graves tipo taiko.
- Camadas: pad desafinado com chorus, baixo, arpejo de cordas dedilhadas (Karplus-Strong) com delay ping-pong, sinos FM, bateria sintetizada, textura e reverb de sala por convolução.
- A cena dirige a música:
  - intensidade ao longo da viagem;
  - pausas estratégicas nas paradas;
  - progressão mais tensa perto do clímax;
  - pancada no clímax;
  - encerramento com o motivo do Mago na tonalidade da trilha.

### `sons2.py`
- **Ambiências que mudam com o lugar:**
  - corrente grave do mar;
  - vento que some com a altitude;
  - ronco de rocha com estalos.
- **Som de movimento** proporcional à velocidade.
- **Fontes 3D** (avião, estação, peixe), com pan, atraso entre os ouvidos, Doppler e filtro de distância.
- **Chegadas:** sonar com eco entre as paredes, bipe de rádio e rocha com detritos.
- **Texturas:** rangido de casco sob pressão, batimento cardíaco, zumbido magnético, coro sintético e portal.

```bash
cbenv/bin/python geracao2/dub2.py portal_oceano          # dublagem
python3 geracao2/jornada.py portal_oceano test 0.3 25 43  # quadros de teste
python3 geracao2/jornada.py portal_oceano audio           # só a mixagem (imprime o QA)
python3 geracao2/jornada.py portal_oceano                 # vídeo final -> oceano/portal1_oceano.mp4
python3 geracao2/capa.py portal_oceano 25.8 "DESCI 11 KM" "NO FUNDO DO MAR" oceano/capa.jpg
```
