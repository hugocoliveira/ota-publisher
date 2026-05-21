# OTA Publisher — Manual de Uso

Ferramenta web local para publicar atualizações OTA (Over-The-Air) de aplicativos Android via GitHub Releases.

---

## Como funciona

O OTA Publisher automatiza 3 passos a cada publicação:

1. Cria um **GitHub Release** no repositório do app com a tag da versão (ex: `v1.3`)
2. Faz **upload do APK** como asset desse release
3. Atualiza o arquivo **`version.json`** no branch configurado, com a URL pública do APK, versionCode, versionName e notas da versão

Os apps Android consultam o `version.json` para saber se há nova versão disponível e, se houver, baixam o APK diretamente pelo link do release.

---

## Pré-requisitos

- Python 3.8 ou superior
- pip
- Android Studio

---

## Instalação

```bash
# 1. Acesse a pasta do projeto
cd ota-publisher

# 2. Instale as dependências
pip install -r requirements.txt
```

---

## Configuração inicial

Abra o arquivo `config.json` e preencha com suas credenciais do GitHub:

```json
{
  "githubOwner": "seu-usuario-ou-organizacao",
  "githubToken": "ghp_SeuTokenAqui"
}
```

| Campo | Descrição |
|---|---|
| `githubOwner` | Nome do usuário ou organização dona dos repositórios no GitHub |
| `githubToken` | Personal Access Token do GitHub com permissão `repo` |

> **Como gerar o token:** GitHub → Settings → Developer settings → Personal access tokens → Generate new token → marque o escopo `repo` → copie e cole aqui.

---

## Iniciando a aplicação

```bash
python app.py
```

Acesse no navegador: **http://localhost:5000**

---

## Fluxo completo — do código ao dispositivo

```
1. Modificar o código no Android Studio
         ↓
2. Gerar o APK Release (assinado com o keystore)
         ↓
3. Publicar via OTA Publisher (http://localhost:5000)
         ↓
4. version.json atualizado no GitHub
         ↓
5. App nos dispositivos detecta nova versão
         ↓
6. Usuário aceita → app baixa e instala automaticamente
```

> A instalação manual do APK no dispositivo só é necessária **na primeira vez**. Após isso, todas as atualizações são feitas via OTA.

---

## Gerando o APK Release

### O que é o Keystore

O keystore é um arquivo `.jks` que contém a chave criptográfica usada para assinar o APK. O Android exige que todas as versões de um app sejam assinadas com o **mesmo keystore**. Se o keystore for perdido, não é possível publicar atualizações sem desinstalar o app em todos os dispositivos.

> **Guarde o arquivo `.jks` e as senhas em local seguro, fora do repositório Git.**

---

### Passo 1 — Configurar o Keystore no projeto

Abra o arquivo `app/build.gradle` do projeto Android e adicione o bloco `signingConfigs` dentro de `android {}`:

```groovy
android {

    signingConfigs {
        release {
            storeFile file("caminho/para/seu-keystore.jks")
            storePassword "senhaDoKeystore"
            keyAlias "aliasChave"
            keyPassword "senhaDaChave"
        }
    }

    buildTypes {
        release {
            signingConfig signingConfigs.release
            minifyEnabled false
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'
        }
    }
}
```

Após salvar, clique em **Sync Project** (ícone do elefante no Android Studio).

---

### Passo 2 — Criar o Keystore (apenas na primeira vez)

Se ainda não tem um keystore, crie um pelo Android Studio:

1. `Build → Generate Signed Bundle/APK`
2. Selecione **APK** → Next
3. Em **Key store path**, clique em **Create new...**
4. Preencha os campos:

| Campo | Descrição |
|---|---|
| Key store path | Onde salvar o arquivo `.jks` (fora da pasta do projeto) |
| Password | Senha do keystore |
| Key > Alias | Nome da chave (ex: `key0`) |
| Key > Password | Senha da chave |
| Validity | 25 anos ou mais |
| Certificate | Preencha ao menos o campo **First and Last Name** |

5. Clique em **OK** → o keystore é criado
6. Atualize o `build.gradle` com os dados preenchidos acima

> Se o keystore já existe (app já estava em produção), use o arquivo `.jks` original e as senhas originais. Nunca crie um novo keystore para um app já instalado nos dispositivos.

---

### Passo 3 — Gerar o APK Release

1. No Android Studio: `Build → Generate Signed Bundle/APK`
2. Selecione **APK** → Next
3. Informe o keystore, as senhas e o alias → Next
4. Selecione o build variant **release**
5. Clique em **Finish**

O APK gerado estará em:
```
app/release/app-release.apk
```

---

## Como publicar uma nova versão

1. Inicie o OTA Publisher: `python app.py`
2. Abra **http://localhost:5000** no navegador
3. Selecione o **Aplicativo** no menu suspenso
4. Preencha o **VersionCode** — número inteiro crescente (ex: se estava em `4`, coloque `5`)
5. Preencha o **VersionName** — versão legível (ex: `1.3.0`)
6. Clique na área de upload e selecione o `app-release.apk` gerado, ou arraste-o diretamente
7. Escreva as **Notas da versão** descrevendo as mudanças (opcional)
8. Clique em **Publicar**

Ao concluir, a tela exibe um link direto para o release criado no GitHub.

---

## Instalação inicial nos dispositivos

A instalação manual é feita **somente na primeira vez** ou quando há troca de assinatura (ex: migração de debug para release).

### Por que não posso instalar sobre uma versão debug?

O Android identifica o app pela combinação de **package name + assinatura do keystore**. Uma build `debug` usa uma chave de teste gerada automaticamente pelo Android Studio. Uma build `release` usa o keystore definitivo. Como as assinaturas são diferentes, o Android interpreta como apps distintos e bloqueia a instalação por segurança.

### Procedimento de instalação inicial

1. **Desinstale** o app do dispositivo (se houver uma versão debug ou de outro keystore instalada)
2. Transfira o `app-release.apk` para o dispositivo (cabo USB, e-mail, Google Drive, etc.)
3. No dispositivo, localize o arquivo e toque para instalar
4. Se solicitado, habilite **"Instalar de fontes desconhecidas"** nas configurações do dispositivo
5. Conclua a instalação

A partir daí, todas as atualizações futuras serão feitas via OTA — o app detecta automaticamente e instala sem intervenção manual.

---

## O que acontece quando o OTA detecta uma nova versão

1. O app abre e consulta o `version.json` no GitHub
2. Compara o `versionCode` do arquivo com o `versionCode` instalado no dispositivo
3. Se o do GitHub for maior, exibe um aviso de atualização disponível
4. O usuário confirma → o app baixa o APK pelo `apkUrl` e instala automaticamente

---

## Como adicionar um novo repositório

Os repositórios disponíveis estão definidos em dois arquivos que precisam ser editados juntos.

### Passo 1 — Editar `app.py`

Localize o dicionário `APPS` no início do arquivo (linha ~10) e adicione uma nova entrada seguindo o padrão:

```python
APPS = {
    "Menu Automático": {
        "packageId": "com.lit.aplicacaomenuautomatico",
        "repo": "MenuAutomatico",
        "branch": "main_MenuAutomatico",
    },
    "Entrada Transporte": {
        "packageId": "com.entrada.transporte",
        "repo": "EntradaTransporte",
        "branch": "master",
    },
    # Adicione aqui o novo app:
    "Nome Exibido no Menu": {
        "packageId": "com.suaempresa.nomedoapp",
        "repo": "NomeDoRepositorioNoGitHub",
        "branch": "main",
    },
}
```

| Campo | Descrição |
|---|---|
| `"Nome Exibido no Menu"` | Texto que aparece no seletor da interface |
| `packageId` | Package ID do app Android (ex: `com.empresa.app`) |
| `repo` | Nome exato do repositório no GitHub |
| `branch` | Branch onde o `version.json` será atualizado |

### Passo 2 — Editar `templates/index.html`

Localize o `<select id="appName">` (linha ~182) e adicione um `<option>` com o mesmo nome usado no dicionário:

```html
<select id="appName" name="appName" required>
  <option value="">Selecione...</option>
  <option value="Menu Automático">Menu Automático</option>
  <option value="Entrada Transporte">Entrada Transporte</option>
  <option value="Entrada Fornecimento">Entrada Fornecimento</option>
  <!-- Adicione aqui, com o mesmo texto do dicionário APPS: -->
  <option value="Nome Exibido no Menu">Nome Exibido no Menu</option>
</select>
```

> **Atenção:** o `value` do `<option>` deve ser **idêntico** à chave usada no dicionário `APPS` do `app.py`, incluindo acentos e maiúsculas.

### Passo 3 — Reiniciar a aplicação

Pare o servidor (`Ctrl+C`) e inicie novamente:

```bash
python app.py
```

O novo app já aparecerá no menu.

---

## Estrutura dos arquivos

```
ota-publisher/
├── app.py              # Backend Flask — lógica de publicação e lista de apps
├── config.json         # Credenciais do GitHub (não versionar publicamente)
├── requirements.txt    # Dependências Python
└── templates/
    └── index.html      # Interface web
```

---

## O que é o `version.json`

Após cada publicação, o arquivo `version.json` no branch do repositório é atualizado com o seguinte conteúdo:

```json
{
  "versionCode": 5,
  "versionName": "1.3.0",
  "apkUrl": "https://github.com/owner/repo/releases/download/v1.3.0/app-release.apk",
  "releaseNotes": "Correção de bug na tela inicial"
}
```

O app Android lê este arquivo para comparar o `versionCode` atual com o instalado. Se for maior, baixa o APK pelo `apkUrl` e solicita a atualização ao usuário.

---

## Erros comuns

| Erro | Causa provável | Solução |
|---|---|---|
| `Configure o githubToken` | Token não preenchido no `config.json` | Preencha o campo `githubToken` |
| `422 Unprocessable Entity` | Tag da versão já existe no repositório | Use um `versionName` diferente do já publicado |
| `404 Not Found` | Repositório ou branch inexistente | Verifique os campos `repo` e `branch` no dicionário `APPS` |
| `401 Unauthorized` | Token inválido ou expirado | Gere um novo Personal Access Token no GitHub |
| `App não reconhecido` | Nome no HTML diferente do dicionário `APPS` | Certifique-se de que o `value` do `<option>` é idêntico à chave no `app.py` |
| `CONFLITO COM PACOTE EXISTENTE` | APK assinado com keystore diferente do instalado | Desinstale o app do dispositivo e instale o novo APK manualmente |
| Variant `release` não aparece | `signingConfig` não configurado no `build.gradle` | Adicione o bloco `signingConfigs` conforme descrito neste manual |
