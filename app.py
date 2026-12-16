import os
import html
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()


def perguntar_gemini(texto_usuario):
    if not GEMINI_API_KEY:
        print("Erro: GEMINI_API_KEY nao configurada.", flush=True)
        return "Desculpe, senhor. A chave do Gemini não está configurada por aqui."

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    prompt = (
        "Você é o Jarvis, um assistente de voz inteligente, calmo, direto e natural, "
        "inspirado no assistente do Homem de Ferro. Responda em português do Brasil "
        "como uma conversa normal em voz alta, em até 3 frases curtas, sem soar robótico, "
        "e sem usar asteriscos, emojis ou formatação Markdown. "
        f"O usuário disse: {texto_usuario}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }

    try:
        r = requests.post(url, json=payload, timeout=7)
        dados = r.json()

        if r.status_code != 200:
            msg_erro = dados.get("error", {}).get("message", r.text)
            print(f"Erro HTTP Gemini ({r.status_code}): {msg_erro}", flush=True)
            return "Desculpe, senhor. Tive uma falha temporária ao consultar meus servidores."

        candidatos = dados.get("candidates") or []
        partes = (
            candidatos[0]
            .get("content", {})
            .get("parts", [])
            if candidatos else []
        )
        resposta = partes[0].get("text", "") if partes else ""

        if not resposta.strip():
            print(f"Resposta vazia do Gemini: {dados}", flush=True)
            return "Não consegui elaborar uma resposta agora, senhor. Pode tentar de novo?"

        return resposta.replace("*", "").strip()

    except Exception as e:
        print(f"Excecao ao consultar Gemini: {repr(e)}", flush=True)
        return "Desculpe, senhor. Tive uma falha temporária ao consultar meus servidores."


def formatar_ssml_jarvis(texto):
    texto_seguro = html.escape(texto)
    return f'<speak><voice name="Ricardo">{texto_seguro}</voice></speak>'


def resposta_alexa(texto, encerrar=False):
    return jsonify({
        "version": "1.0",
        "response": {
            "outputSpeech": {
                "type": "SSML",
                "ssml": formatar_ssml_jarvis(texto)
            },
            "reprompt": {
                "outputSpeech": {
                    "type": "SSML",
                    "ssml": formatar_ssml_jarvis("Pode falar, senhor.")
                }
            },
            "shouldEndSession": encerrar
        }
    })


@app.route("/", methods=["GET"])
def health():
    return "Jarvis online", 200


@app.route("/alexa", methods=["POST"])
def alexa_webhook():
    body = request.get_json(silent=True) or {}
    req = body.get("request", {})
    req_type = req.get("type", "")

    if req_type == "LaunchRequest":
        return resposta_alexa("Sistemas online. Pode falar, senhor.")

    if req_type == "IntentRequest":
        intent = req.get("intent", {})
        nome_intent = intent.get("name", "")

        if nome_intent == "PerguntarJarvisIntent":
            slot_pergunta = intent.get("slots", {}).get("pergunta", {})
            pergunta = (slot_pergunta.get("value") or "").strip()
            if not pergunta:
                return resposta_alexa("Não peguei o que você disse. Pode repetir?")
            resposta = perguntar_gemini(pergunta)
            return resposta_alexa(resposta)

        if nome_intent == "AMAZON.FallbackIntent":
            return resposta_alexa("Fala de novo o que você quer saber, senhor.")

        if nome_intent in ("AMAZON.StopIntent", "AMAZON.CancelIntent"):
            return resposta_alexa("Encerrando por aqui. Até mais, senhor.", encerrar=True)

        if nome_intent == "AMAZON.HelpIntent":
            return resposta_alexa("É só falar o que você quer saber que eu respondo.")

    return resposta_alexa("Pode repetir, senhor?")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
