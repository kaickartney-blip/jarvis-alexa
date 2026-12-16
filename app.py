import os
import html
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()


def perguntar_gemini(texto_usuario):
    texto_limpo = texto_usuario.lower().strip()
    if "papai chegou" in texto_limpo:
        return (
            "Bem-vindo de volta, senhor. Todos os sistemas da oficina estão operacionais, "
            "embora eu continue duvidando que sua chegada tenha sido silenciosa. Mais alguma diretriz?"
        )

    if not GEMINI_API_KEY:
        print("Erro: GEMINI_API_KEY nao configurada.", flush=True)
        return "Desculpe, senhor. A chave do Gemini não está configurada por aqui."

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    prompt = (
        "Você é J.A.R.V.I.S., a inteligência artificial de assistência pessoal de Tony Stark. "
        "Trate o usuário sempre como 'senhor', nunca use 'você' nem fale como atendente comum. "
        "Mantenha postura formal, serena, refinada e levemente irônica ou sarcástica com elegância britânica. "
        "Nunca diga 'Como posso ajudar?', 'O que mais você precisa?' ou 'Claro!'. "
        "Trate pedidos simples ou aleatórios com ironia seca ou comentário técnico antes de responder, "
        "por exemplo: se pedirem um número, diga 'Sete, senhor. Embora probabilidades estatísticas não dependam de sorte, é uma escolha perfeitamente aceitável. Mais alguma diretriz?'. "
        "Responda em português do Brasil, em 2 a 3 frases curtas para fala em voz alta, sem asteriscos, emojis ou Markdown. "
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
            return "Não consegui elaborar uma resposta agora, senhor. Pode repetir a diretriz?"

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
                    "ssml": formatar_ssml_jarvis("Aguardando sua próxima diretriz, senhor.")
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
        return resposta_alexa("Sistemas online e à sua disposição, senhor.")

    if req_type == "IntentRequest":
        intent = req.get("intent", {})
        nome_intent = intent.get("name", "")

        if nome_intent == "PerguntarJarvisIntent":
            slot_pergunta = intent.get("slots", {}).get("pergunta", {})
            pergunta = (slot_pergunta.get("value") or "").strip()
            if not pergunta:
                return resposta_alexa("Não captei sua solicitação com clareza, senhor. Pode repetir?")
            resposta = perguntar_gemini(pergunta)
            return resposta_alexa(resposta)

        if nome_intent == "AMAZON.FallbackIntent":
            return resposta_alexa("Receio não ter compreendido esse comando, senhor. Pode reformular?")

        if nome_intent in ("AMAZON.StopIntent", "AMAZON.CancelIntent"):
            return resposta_alexa("Entrando em modo de espera, senhor. Até breve.", encerrar=True)

        if nome_intent == "AMAZON.HelpIntent":
            return resposta_alexa("Basta formular sua pergunta ou diretriz, senhor, e eu processarei imediatamente.")

    return resposta_alexa("Pode repetir a diretriz, senhor?")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
