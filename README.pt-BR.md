# FeelGaze

🌐 [English](README.md) | **Português**

**Controle o computador com os olhos e a boca, sem usar as mãos.**

O FeelGaze é uma tecnologia assistiva para pessoas com limitações motoras severas. Ele usa apenas a webcam do computador: o olhar move o cursor, e abrir a boca liga ou desliga o clique.

> Projeto criado como Trabalho de Conclusão de Curso (TCC) e apresentado na FEMIC. Ainda em fase de testes.

---

## Como funciona

1. **Calibração**: na primeira vez, o FeelGaze mostra 9 pontos na tela, um de cada vez. Você olha para cada ponto e o programa aprende como seus olhos se movem. Leva uns 20 segundos.
2. **Cursor**: depois disso, o cursor vai para onde você olha.
3. **Clique**: abra a boca por um instante para ligar o clique. Com o clique ligado, um anel azul aparece em volta do cursor quando você para o olhar em um lugar; quando o anel completa, o FeelGaze clica.

| Ação do usuário | O que acontece |
|---|---|
| Olhar para um ponto da tela | O cursor vai para lá |
| Abrir a boca (por meio segundo) | Liga ou desliga o clique (com som) |
| Parar o olhar em um lugar | O anel enche e o FeelGaze clica ali |
| Piscar | O cursor fica parado (piscar não mexe o cursor) |
| Olhar para o canto superior direito (com o clique ligado) | Abre a janela de ajustes |

Um aviso no canto da tela mostra se o clique está **ATIVADO** ou **DESATIVADO**, e avisa quando o rosto não está aparecendo na câmera.

### Modos: olhos ou cabeça

- **Olhos** (padrão): o cursor segue o olhar. Mede a posição da íris em relação aos cantos do olho, então mexer a cabeça de lado não tira o cursor do lugar.
- **Cabeça**: o cursor segue para onde o nariz aponta. É mais estável e bom para quem consegue mexer um pouco a cabeça. Na calibração, vire a cabeça de verdade até cada ponto (não só os olhos).

Cada modo tem sua própria calibração.

### Teclas (com a janela da câmera selecionada)

| Tecla | O que faz |
|---|---|
| `Q` ou `Esc` | Fecha o FeelGaze |
| `C` | Calibra de novo |
| `Espaço` | Pausa ou retoma o controle do cursor |

As teclas são para quem ajuda a pessoa usuária. Quem usa só o olhar pode fazer tudo pela janela de ajustes, inclusive calibrar de novo e encerrar o programa.

### Janela de ajustes

Botões grandes, pensados para clicar com o olhar:

- **Olhos ou Cabeça**: como controlar o cursor.
- **Velocidade do cursor**: mais baixo pede movimentos maiores e deixa o cursor mais calmo.
- **Tempo para clicar**: quanto tempo olhando parado até o clique.
- **Tolerância do clique**: quanto o cursor pode tremer sem cancelar o clique.
- **Suavidade do cursor**: mais suave fica mais estável, porém mais lento.
- **Sensibilidade da boca**: quanto é preciso abrir a boca para ligar ou desligar o clique.
- **Sons**: liga ou desliga os sons de clique.
- **Calibrar de novo** e **Encerrar FeelGaze**.

As preferências ficam em `settings/config.json` e a calibração em `settings/calibration.json`.

## Tecnologias

- **Python**: lógica principal
- **MediaPipe Face Landmarker**: encontra 478 pontos do rosto, incluindo as íris
- **OpenCV**: lê a webcam e desenha a tela de calibração
- **PyAutoGUI**: move o cursor e clica
- **PyQt5**: janela de ajustes
- **Electron**: aviso na tela e anel de progresso do clique

## Requisitos

- macOS (por enquanto só foi testado no Mac)
- Python 3.10 ou mais novo
- Node.js 18 ou mais novo (para o aviso na tela)
- Uma webcam

## Instalação

1. Baixe o projeto:

   ```bash
   git clone https://github.com/Gabrielgsoares/FeelGaze.git
   cd FeelGaze
   ```

2. Crie e ative um ambiente virtual do Python:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Instale as dependências do Python:

   ```bash
   pip install -r requirements.txt
   ```

4. Instale as dependências do aviso na tela (Electron):

   ```bash
   cd overlay
   npm install
   cd ..
   ```

## Como usar

```bash
python src/tracking.py
```

Na primeira vez, o macOS vai pedir duas permissões para o Terminal (ou para o programa que você usa para rodar o código). Libere as duas em **Ajustes do Sistema → Privacidade e Segurança**:

- **Câmera**: para ver o seu rosto.
- **Acessibilidade**: para mover o cursor e clicar. Se faltar, o FeelGaze avisa no Terminal.

Dicas para funcionar melhor:

- Luz de frente para o rosto (evite janela atrás de você).
- Fique a uns 50 cm da tela, com o rosto inteiro aparecendo na câmera.
- Se mudar muito de posição, calibre de novo (tecla `C` ou botão nos ajustes).

## Testes automáticos

Os testes verificam a lógica do FeelGaze (calibração, filtro do cursor, clique, ajustes) sem precisar de câmera:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Eles também rodam sozinhos no GitHub a cada pull request.

## Estrutura do projeto

```
FeelGaze/
├── src/
│   ├── tracking.py          # Programa principal: junta tudo
│   ├── face_tracker.py      # Encontra o rosto na imagem (MediaPipe)
│   ├── face_geometry.py     # Medidas do rosto: íris, piscada, boca, nariz
│   ├── gaze_model.py        # Calibração: transforma medidas em ponto na tela
│   ├── calibration_ui.py    # Tela de calibração com os 9 pontos
│   ├── filters.py           # Filtro que deixa o cursor estável
│   ├── gestures.py          # Clique por fixação e gestos de "segurar"
│   ├── config.py            # Preferências: padrões, limites, leitura e gravação
│   ├── settings_window.py   # Janela de ajustes
│   ├── overlay_client.py    # Conversa com o aviso na tela
│   └── ui_text.py           # Escreve texto com acentos nas imagens
├── overlay/                 # Aviso na tela e anel do clique (Electron)
├── models/                  # Modelo do rosto do MediaPipe
├── tests/                   # Testes automáticos
├── settings/                # Preferências e calibração (criadas ao usar)
├── requirements.txt         # Dependências do Python
└── requirements-dev.txt     # Dependências dos testes
```

## Limitações conhecidas

- A precisão depende da webcam e da luz. Com uma webcam comum, dá para acertar botões médios e grandes; ícones muito pequenos ainda são difíceis.
- Ainda não existe um aplicativo `.app` para Mac. Por enquanto, o FeelGaze roda direto pelo Python.
- Usa só a tela principal.

## Próximos passos

- [x] Calibração do olhar
- [ ] Aplicativo para Mac (`.app`)
- [ ] Suporte a Windows

## Autor

**Gabriel Gonçalves Soares**
