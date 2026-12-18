# FeelGaze

🌐 [English](README.md) | **Português**

**Controle o computador com os olhos e a boca, sem usar as mãos.**

O FeelGaze é uma tecnologia assistiva para pessoas com limitações motoras severas. Ele usa apenas a webcam do computador: o movimento dos olhos move o cursor, e abrir a boca liga ou desliga o clique.

> Projeto criado como Trabalho de Conclusão de Curso (TCC) e apresentado na FEMIC. Ainda em fase de testes.

---

## Como funciona

| Ação do usuário | O que acontece |
|---|---|
| Mover os olhos | O cursor do mouse acompanha o movimento |
| Abrir a boca | Liga ou desliga o clique automático |
| Parar o olhar em um ponto | Depois do tempo de fixação, o FeelGaze clica ali |
| Olhar para o canto superior direito por 3 segundos | Abre a janela de ajustes (com o clique ligado) |
| Apertar `q` na janela da câmera | Fecha o programa |

Um pequeno aviso no canto da tela mostra se o clique está **ATIVADO** ou **DESATIVADO**.

Na janela de ajustes dá para mudar:

- **Sensibilidade**: quanto o cursor anda para cada movimento dos olhos.
- **Tempo de fixação**: quanto tempo é preciso olhar para um ponto até o clique acontecer.

As preferências ficam salvas em `settings/config.json`.

## Tecnologias

- **Python**: lógica principal
- **MediaPipe Face Mesh**: encontra o rosto, os olhos e a boca na imagem da câmera
- **OpenCV**: lê a webcam
- **PyAutoGUI**: move o cursor e clica
- **PyQt5**: janela de ajustes e indicador de progresso
- **Electron**: aviso na tela mostrando se o clique está ligado

## Requisitos

- macOS (por enquanto só funciona no Mac)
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
- **Acessibilidade**: para mover o cursor e clicar.

## Estrutura do projeto

```
FeelGaze/
├── src/
│   ├── tracking.py          # Programa principal: câmera, olhos, boca e clique
│   ├── settings_window.py   # Janela de ajustes (sensibilidade e tempo de fixação)
│   └── menu_indicator.py    # Círculo de progresso ao abrir os ajustes
├── overlay/                 # Aviso na tela "Clique ATIVADO/DESATIVADO" (Electron)
│   ├── main.js
│   ├── index.html
│   └── package.json
├── settings/                # Preferências do usuário (criadas ao usar o programa)
├── requirements.txt         # Dependências do Python
├── README.md                # Versão em inglês
└── README.pt-BR.md          # Este arquivo (português)
```

## Limitações conhecidas

- O cursor segue a posição do olho na imagem da câmera, por isso movimentos da cabeça também mexem o cursor. Uma etapa de calibração está planejada.
- Ainda não existe um aplicativo `.app` para Mac: o empacotamento esbarra em limitações do MediaPipe. Por enquanto, o FeelGaze roda direto pelo Python.
- Só foi testado no macOS.

## Próximos passos

- [ ] Calibração do olhar
- [ ] Aplicativo para Mac (`.app`)
- [ ] Suporte a Windows

## Autor

**Gabriel Gonçalves Soares**
