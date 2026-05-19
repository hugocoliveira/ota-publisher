import json
import base64
import os
import requests
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# Mapeamento dos apps conhecidos: nome → (packageId, repo, branch)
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
    "Entrada Fornecimento": {
        "packageId": "com.entrada.fornecimento",
        "repo": "EntradaFornecimento",
        "branch": "main",
    },
}


def load_config():
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def github_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def criar_release(owner, repo, token, tag, name, body):
    url = f"https://api.github.com/repos/{owner}/{repo}/releases"
    payload = {
        "tag_name": tag,
        "name": name,
        "body": body,
        "draft": False,
        "prerelease": False,
    }
    resp = requests.post(url, headers=github_headers(token), json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def upload_apk(upload_url, token, apk_bytes, apk_name):
    # A upload_url vem no formato "https://...{?name,label}" — remover o template
    upload_url = upload_url.split("{")[0]
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/vnd.android.package-archive",
    }
    resp = requests.post(
        upload_url,
        headers=headers,
        params={"name": apk_name},
        data=apk_bytes,
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()


def get_file_sha(owner, repo, token, path, branch):
    """Retorna o SHA do arquivo no repo, ou None se não existir."""
    url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
    resp = requests.get(
        url,
        headers=github_headers(token),
        params={"ref": branch},
        timeout=15,
    )
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.json().get("sha")


def atualizar_version_json(owner, repo, token, branch, version_code, version_name, apk_url, release_notes):
    conteudo = {
        "versionCode": int(version_code),
        "versionName": version_name,
        "apkUrl": apk_url,
        "releaseNotes": release_notes,
    }
    conteudo_b64 = base64.b64encode(
        json.dumps(conteudo, indent=2, ensure_ascii=False).encode("utf-8")
    ).decode("utf-8")

    sha = get_file_sha(owner, repo, token, "version.json", branch)

    url = f"https://api.github.com/repos/{owner}/{repo}/contents/version.json"
    payload = {
        "message": f"chore: version.json v{version_name}",
        "content": conteudo_b64,
        "branch": branch,
    }
    if sha:
        payload["sha"] = sha

    resp = requests.put(url, headers=github_headers(token), json=payload, timeout=15)
    resp.raise_for_status()
    return resp.json()


@app.route("/")
def index():
    return render_template("index.html", apps=APPS)


@app.route("/apps")
def get_apps():
    return jsonify(APPS)


@app.route("/publish", methods=["POST"])
def publish():
    try:
        cfg = load_config()
        owner = cfg["githubOwner"]
        token = cfg["githubToken"]

        if token.startswith("ghp_SEU_TOKEN"):
            return jsonify({"ok": False, "erro": "Configure o githubToken em config.json antes de publicar."}), 400

        app_name = request.form.get("appName")
        version_code = request.form.get("versionCode")
        version_name = request.form.get("versionName")
        release_notes = request.form.get("releaseNotes") or "Nova versão disponível"
        apk_file = request.files.get("apk")

        if not all([app_name, version_code, version_name, apk_file]):
            return jsonify({"ok": False, "erro": "Preencha todos os campos obrigatórios."}), 400

        if app_name not in APPS:
            return jsonify({"ok": False, "erro": f"App '{app_name}' não reconhecido."}), 400

        app_cfg = APPS[app_name]
        repo = app_cfg["repo"]
        branch = app_cfg["branch"]
        tag = f"v{version_name}"
        apk_bytes = apk_file.read()
        apk_name = "app-release.apk"

        # Passo 1: criar o GitHub Release
        release = criar_release(owner, repo, token, tag, tag, release_notes)
        upload_url = release["upload_url"]

        # Passo 2: fazer upload do APK
        upload_apk(upload_url, token, apk_bytes, apk_name)

        # Passo 3: montar a apkUrl pública e atualizar version.json
        apk_url = f"https://github.com/{owner}/{repo}/releases/download/{tag}/{apk_name}"
        atualizar_version_json(owner, repo, token, branch, version_code, version_name, apk_url, release_notes)

        return jsonify({
            "ok": True,
            "releaseUrl": release["html_url"],
            "apkUrl": apk_url,
            "versionName": version_name,
            "versionCode": version_code,
        })

    except requests.HTTPError as e:
        detalhe = ""
        try:
            detalhe = e.response.json().get("message", "")
        except Exception:
            pass
        return jsonify({"ok": False, "erro": f"Erro na API do GitHub: {e.response.status_code} — {detalhe}"}), 500
    except Exception as e:
        return jsonify({"ok": False, "erro": str(e)}), 500


if __name__ == "__main__":
    print("OTA Publisher rodando em http://localhost:5000")
    app.run(debug=False, port=5000)
