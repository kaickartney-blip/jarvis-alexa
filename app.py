import os
import html
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

def perguntar_gemini(texto_usuario):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = (
        "Você é o Jarvis, um assistente de voz inteligente, educado e direto, "
        "inspirado no assistente do Homem de Ferro. Responda em português do Brasil, "
        "de forma clara, natural e objetiva para ser lida em voz alta em até 3 frases curtas, "
        f"sem usar asteriscos, emojis ou formatação Markdown. Pergunta: {texto_usuario}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    try:
        r = requests.post(url, json=payload, timeout=8)
        dados = r.json()
        resposta = dados["candidates"][0]["content"]["parts"][0]["text"]
        return resposta.replace("*", "").strip()
    except Exception:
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
                    "ssml": formatar_ssml_jarvis("Mais alguma pergunta, senhor?")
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
        return resposta_alexa("Sistemas online. Em que posso ajudar, senhor?")

    if req_type == "IntentRequest":
        intent = req.get("intent", {})
        nome_intent = intent.get("name", "")

        if nome_intent == "PerguntarJarvisIntent":
            pergunta = intent.get("slots", {}).get("pergunta", {}).get("value", "")
            if not pergunta:
                return resposta_alexa("Não consegui ouvir sua pergunta. Pode repetir?")
            resposta = perguntar_gemini(pergunta)
            return resposta_alexa(resposta)

        if nome_intent in ("AMAZON.StopIntent", "AMAZON.CancelIntent"):
            return resposta_alexa("Encerrando sistemas. Até logo, senhor.", encerrar=True)

        if nome_intent == "AMAZON.HelpIntent":
            return resposta_alexa("Basta dizer pergunte seguido da sua dúvida que eu consulto minha base de dados.")

    return resposta_alexa("Não entendi o comando, senhor.")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
