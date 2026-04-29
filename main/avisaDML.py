import requests
import json
import os
from requests.auth import HTTPBasicAuth

# =============================
# CONFIG
# =============================

JIRA_BASE = "https://jiraps.atlassian.net"
JIRA_SEARCH = f"{JIRA_BASE}/rest/api/3/search"

EMAIL = "lucguerreiro@uolinc.com"
API_TOKEN = "sua api jira"
WEBHOOK  = "seu webhook"

JQL = """
"Request Type" = "Execução scripts DML em banco de dados (SDPE)" 
AND "Executors teams[Select List (multiple choices)]" = Tucuman 
AND (status = "Planning QA (feche a sub-task de QA)" OR status = "Waiting for Scheduled Delivery Time" OR status = "Waiting for approval") 
AND NOT assignee IN (currentUser(), 712020:9a269c8a-d544-4de8-b812-aacf45ca405a, 5d02b917df6c8f0bbd7828a1, 622cdaf58a4bb60068f76683, 712020:3790bd97-8daf-4e22-8469-1ee4fd2bbec5, 712020:1cca08a3-cbd1-4648-864f-b6adb2a0a797, 63407c2b7f85f16777a2e026, 712020:febdb79f-c439-42aa-be38-2ee140f85aa2, 712020:65a24834-0a99-4f81-9444-3525163e65ea, 712020:af042f60-df53-4757-b806-a817f901e69f)
"""

CACHE_FILE = "rfc_enviadas.json"


def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r") as f:
            return json.load(f)
    return []

def save_cache(cache):
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f)


def buscar_rfcs():
    print("Consultando Jira...")

    url = f"{JIRA_BASE}/rest/api/3/search/jql"

    headers = {
        "Accept": "application/json"
    }

    params = {
        "jql": JQL,
        "maxResults": 50,
        "fields": "summary"
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        auth=HTTPBasicAuth(EMAIL, API_TOKEN)
    )

    if response.status_code != 200:
        print("Erro ao buscar RFCs:", response.status_code)
        print(response.text)
        return []

    data = response.json()

    issues = data.get("issues") or data.get("results") or []

    return issues


def enviar_teams(msg):
    payload = {
        "text": msg
    }

    response = requests.post(WEBHOOK, json=payload)

    if response.status_code in (200, 201, 202):
        print("Enviado com sucesso!")
    else:
        print("Erro ao enviar:", response.status_code)
        print(response.text)


def montar_msg(issue):
    try:
        key = issue.get("key", "SEM-KEY")
        summary = issue.get("fields", {}).get("summary", "Sem descrição")

        link = f"{JIRA_BASE}/browse/{key}"

        return (
            "🚨 DML novo na área, galera! 🚨\n\n"
            f"➡️ RFC: {key}\n"
            f"📄 {summary}\n\n"
            f"🔗 {link}\n\n"
            "👉 Bora puxar essa task 👊"
        )
    except Exception as e:
        print("Erro ao montar mensagem:", e)
        return None


def main():
    print("Buscando RFCs...")

    issues = buscar_rfcs()
    cache = load_cache()

    novas = []

    if not issues:
        print("Nenhuma RFC encontrada.")
        return

    for issue in issues:
        key = issue.get("key")

        if not key:
            print("Issue inválida:", issue)
            continue

        if key not in cache:
            print("Nova RFC:", key)

            msg = montar_msg(issue)

            if msg:
                enviar_teams(msg)
                novas.append(key)

    # salvar cache
    cache.extend(novas)
    save_cache(cache)

    print("Finalizado.")


if __name__ == "__main__":
    main()