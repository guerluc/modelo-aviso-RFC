import requests
import json
import warnings
import re
from urllib3.exceptions import InsecureRequestWarning
from datetime import datetime
import os

warnings.simplefilter('ignore', InsecureRequestWarning)


EMAIL = "lucguerreiro@uolinc.com"
API_TOKEN = "sua api jira"
JIRA_URL = "https://jiraps.atlassian.net/rest/api/3/search/jql"
WEBHOOK  = "seu webhook" 

CONTROL_FILE = "enviadas.json"


# item que deseja mostrar na mensagem
#
# exemplos:
# "03"
# "06"
# "07"
# "2.1"

ITEM_IMPACTO = "07"
ITEM_PRODUTO = "02"
CAMPO_PRODUTO = "Nome do Sistema"

# JQL

JQL = """
assignee IN (currentUser(), 712020:9a269c8a-d544-4de8-b812-aacf45ca405a, 5d02b917df6c8f0bbd7828a1, 622cdaf58a4bb60068f76683, 712020:3790bd97-8daf-4e22-8469-1ee4fd2bbec5, 712020:1cca08a3-cbd1-4648-864f-b6adb2a0a797, 63407c2b7f85f16777a2e026, 712020:febdb79f-c439-42aa-be38-2ee140f85aa2, 712020:65a24834-0a99-4f81-9444-3525163e65ea, 712020:af042f60-df53-4757-b806-a817f901e69f)
AND "request type" = "Solicitação de mudança (SDPE)"
AND resolution = Unresolved
AND status = "Waiting for Scheduled Delivery Time"
AND (("change start date[time stamp]" >= startOfDay("+6h")
AND "change start date[time stamp]" <= endOfDay("+6h"))
OR ("change completion date[time stamp]" >= startOfDay() AND "change completion date[time stamp]" <= startOfDay("+6h")))
ORDER BY created DESC
"""


def parse_adf_text(adf):

    if not adf:
        return ""

    linhas = []

    def walk(node):

        if isinstance(node, list):

            for item in node:
                walk(item)

            return

        if not isinstance(node, dict):
            return

        node_type = node.get("type")

        if node_type == "text":
            linhas.append(node.get("text", ""))

        elif node_type == "hardBreak":
            linhas.append("\n")

        for child in node.get("content", []):
            walk(child)

        if node_type in [
            "paragraph",
            "heading",
            "listItem"
        ]:
            linhas.append("\n")

    walk(adf)

    texto = "".join(linhas)

    texto = re.sub(r"\n{3,}", "\n\n", texto)

    return texto.strip()


def pegar_item(texto, item):

    texto = texto.replace("\r\n", "\n")

    pattern = rf"{re.escape(item)}\s*-\s*.*?:\s*(.*?)(?=\n(?:\d+(?:\.\d+)?)\s*-|\Z)"

    match = re.search(
        pattern,
        texto,
        re.DOTALL
    )

    if match:
        return match.group(1).strip()

    return ""


def extrair_campo(texto, campo):

    linhas = texto.splitlines()

    for linha in linhas:

        linha = linha.strip()

        if linha.lower().startswith(campo.lower()):

            partes = linha.split(":", 1)

            if len(partes) > 1:
                return partes[1].strip()

    return "N/A"



def load_sent():

    if not os.path.exists(CONTROL_FILE):
        return []

    with open(CONTROL_FILE, "r") as f:
        return json.load(f)

def save_sent(data):

    with open(CONTROL_FILE, "w") as f:
        json.dump(data, f, indent=2)



def buscar_rfcs():

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

    payload = {
        "jql": JQL,
        "maxResults": 50,
        "fields": [
            "summary",
            "status",
            "customfield_10008",
            "customfield_10009",
            "customfield_10646"
        ]
    }

    response = requests.post(
        JIRA_URL,
        headers=headers,
        auth=(EMAIL, API_TOKEN),
        json=payload,
        verify=False
    )

    if response.status_code != 200:

        print("Erro ao buscar Jira:")
        print(response.text)

        return []

    return response.json().get("issues", [])



def montar_mensagem(issue):

    fields = issue["fields"]

    rfc = issue["key"]

    summary = fields.get("summary", "")

    raw_description = fields.get("customfield_10646", "")

    description = parse_adf_text(raw_description)


    impacto = pegar_item(
        description,
        ITEM_IMPACTO
    )



    bloco_produto = pegar_item(
        description,
        ITEM_PRODUTO
    )

    produto = extrair_campo(
        bloco_produto,
        CAMPO_PRODUTO
    )



    start = fields.get("customfield_10008")

    end = fields.get("customfield_10009")

    try:

        start = datetime.fromisoformat(start).strftime("%d/%m às %H:%M")

        end = datetime.fromisoformat(end).strftime("%d/%m às %H:%M")

    except:

        start = "N/A"
        end = "N/A"


    mensagem = (
        "🚨📣 SEM CRISE 📣🚨\n\n"

        f"➡️ Mudança: {rfc} {summary}\n\n"

        f"➡️ Impacto: {impacto}\n\n"

        f"➡️ Produto: {produto}\n\n"

        "━━━━━━━━━━━━━━━━━━\n\n"

        f"🕒 INÍCIO: {start}\n\n"

        f"🕒 FIM: {end}\n\n"

        "━━━━━━━━━━━━━━━━━━\n\n"

        "➡️ Status: Aguardando Janela..."
    )

    return mensagem



def enviar_teams(msg):

    payload = {
        "text": msg
    }

    r = requests.post(
        WEBHOOK,
        json=payload,
        verify=False
    )

    if r.status_code in (200, 201, 202):

        print("Enviado!")

    else:

        print("Erro Teams:")
        print(r.text)



def main():

    print("Buscando RFCs...")

    enviadas = load_sent()

    issues = buscar_rfcs()

    print(f"RFCs encontradas: {len(issues)}")

    for issue in issues:

        rfc_id = issue["key"]

        if rfc_id in enviadas:
            continue

        print(f"Nova RFC: {rfc_id}")

        msg = montar_mensagem(issue)

        print(msg)

        enviar_teams(msg)

        enviadas.append(rfc_id)

    save_sent(enviadas)

    print("Finalizado.")


if __name__ == "__main__":
    main()