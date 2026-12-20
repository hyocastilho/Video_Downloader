# PyDownloader Moderno

Aplicativo gráfico para analisar vídeos do YouTube e baixá-los como vídeo ou somente áudio. A interface é feita com Python e PySide6; a extração e os downloads usam o [yt-dlp](https://github.com/yt-dlp/yt-dlp).

## Recursos

- Análise da URL para mostrar o título e a resolução máxima disponível.
- Download de vídeo em MP4, combinando vídeo e áudio quando necessário.
- Download somente do áudio com escolha de formato: melhor disponível, MP3, WAV, M4A, AAC, FLAC, Opus, Vorbis ou ALAC.
- Análise e downloads executados em segundo plano, com botão para cancelar e progresso durante o download.
- A análise ignora playlists e usa tempo limite nas conexões para evitar esperas indefinidas.
- Mensagens de erro do yt-dlp exibidas para facilitar o diagnóstico.
- Arquivos salvos na pasta `Downloads`, criada no diretório de onde o aplicativo foi iniciado.

## Requisitos

- Python 3.13 recomendado.
- Node.js ou Deno instalado para o yt-dlp resolver os desafios JavaScript atuais do YouTube. O aplicativo detecta esses runtimes automaticamente.
- FFmpeg instalado e disponível no `PATH`. Ele é necessário para mesclar vídeo e áudio e para converter o áudio para formatos como MP3 e WAV.
- Conexão com a internet e uma URL de vídeo que possa ser acessada pelo yt-dlp.

### Instalar o FFmpeg

**Windows**

1. Instale uma compilação do FFmpeg, por exemplo, a versão `essentials` disponível em [gyan.dev/ffmpeg/builds](https://www.gyan.dev/ffmpeg/builds/).
2. Adicione a pasta `bin` do FFmpeg ao `PATH` do Windows.
3. Abra um novo terminal e confirme com `ffmpeg -version`.

**macOS**

```bash
brew install ffmpeg
ffmpeg -version
```

**Ubuntu/Debian**

```bash
sudo apt update
sudo apt install ffmpeg
ffmpeg -version
```

## Instalação

Clone o repositório e entre na pasta do projeto:

```bash
git clone https://github.com/hyocastilho/Video_Downloader.git
cd Video_Downloader
```

Crie e ative um ambiente virtual.

Se a pasta `.venv` já existir e tiver sido criada com outra instalação do Python, renomeie ou remova essa pasta antes de criar o ambiente. Ambientes virtuais não devem ser copiados entre computadores.

**Windows — PowerShell**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Se o comando `py` não estiver disponível, use `python -m venv .venv` com uma instalação compatível do Python.

**Windows — Prompt de Comando**

```bat
py -3.13 -m venv .venv
.venv\Scripts\activate.bat
```

**macOS/Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Instale as dependências:

**Windows — PowerShell (sem precisar ativar o ambiente)**

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**macOS/Linux** — com o ambiente virtual ativado:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Executar

No Windows, execute diretamente pelo interpretador do ambiente virtual:

```powershell
.\.venv\Scripts\python.exe Video_Downloader.py
```

No macOS/Linux, com o ambiente virtual ativado:

```bash
python Video_Downloader.py
```

1. Cole uma URL acessível e clique em **Analisar URL**.
2. Escolha **Vídeo** ou **Som somente**.
3. Para áudio, selecione o formato desejado. **Melhor disponível** preserva o formato de áudio que o yt-dlp selecionar e não exige FFmpeg; MP3, WAV e os demais formatos convertem o áudio usando FFmpeg.
4. Clique em **Baixar Vídeo** ou **Baixar Áudio**. O arquivo aparecerá na pasta `Downloads`.

WAV é um formato sem compressão e pode ocupar bastante espaço. Formatos como MP3 e AAC são comprimidos.
O cancelamento de downloads interrompe a transferência na próxima atualização de progresso. Durante a análise, o cancelamento é concluído quando a requisição de rede em andamento termina (tempo limite de 15 segundos).

## Atualizar dependências

Para atualizar o yt-dlp e outros pacotes conforme as versões permitidas em `requirements.txt`:

```bash
python -m pip install --upgrade -r requirements.txt
```

## Solução de problemas

- **“FFmpeg não encontrado”**: instale o FFmpeg, adicione sua pasta ao `PATH` e reinicie o terminal e o aplicativo.
- **Download somente de áudio**: a opção **Melhor disponível** baixa o áudio sem conversão; os outros formatos exigem FFmpeg no `PATH`.
- **Erro HTTP 403 ou formatos de áudio ausentes no YouTube**: instale Node.js ou Deno, atualize as dependências e reinicie o aplicativo. O yt-dlp precisa de um runtime JavaScript para extrair alguns formatos; o aplicativo habilita automaticamente os runtimes encontrados no `PATH`.
- **Falha ao analisar a URL**: confira se a URL está correta e se o vídeo pode ser reproduzido no seu navegador. Vídeos privados, indisponíveis na região ou que exijam autenticação podem não ser acessíveis pelo yt-dlp. A mensagem exibida inclui o detalhe retornado pela ferramenta.
- **Erro do yt-dlp em vídeos do YouTube**: atualize as dependências com o comando acima e tente novamente. Mudanças no YouTube podem afetar a extração; alguns vídeos também podem estar indisponíveis para ferramentas externas.
- **PowerShell não ativa o ambiente ou usa outro Python**: feche os terminais que já estavam abertos e use os comandos diretos `.\.venv\Scripts\python.exe` acima. No PowerShell, `Activate.ps1` é o script de ativação; `activate.bat` é destinado ao Prompt de Comando.
- **Projeto em SSD externo**: o código pode ficar no SSD, mas ambientes virtuais são específicos da máquina e não devem ser copiados entre computadores. Se mudar o SSD para outro PC, crie um novo `.venv` nesse computador.
- **Ativação bloqueada no PowerShell**: use os comandos diretos acima ou o Prompt de Comando e o comando de ativação indicado na instalação.

Baixe apenas conteúdo que você tenha autorização para salvar e respeite os direitos autorais e os termos de serviço da plataforma.
