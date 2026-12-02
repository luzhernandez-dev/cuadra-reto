"""Capa de LLM agnóstica.

- Si hay una API key configurada (OPENAI_API_KEY, ANTHROPIC_API_KEY o
  GEMINI_API_KEY), se llama al proveedor correspondiente para redactar,
  clasificar y contestar.
- Si no, se usa una plantilla determinista (reglas) que ya funciona
  sin ninguna dependencia ni clave.

Así el flujo corre siempre, y "enchufar" un modelo es solo poner la clave.
Gemini (capa gratuita de Google AI Studio) es el camino recomendado para la
demo: https://aistudio.google.com/apikey
"""
import json
import os
import urllib.request

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-3-5-haiku-latest")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")


def available():
    """Devuelve el proveedor disponible o None."""
    if OPENAI_API_KEY:
        return "openai"
    if ANTHROPIC_API_KEY:
        return "anthropic"
    if GEMINI_API_KEY:
        return "gemini"
    return None


def _post_json(url, payload, headers):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _call_openai(system, user):
    data = _post_json(
        "https://api.openai.com/v1/chat/completions",
        {
            "model": OPENAI_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.7,
            "max_tokens": 300,
        },
        {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"},
    )
    return data["choices"][0]["message"]["content"].strip()


def _call_anthropic(system, user):
    data = _post_json(
        "https://api.anthropic.com/v1/messages",
        {
            "model": ANTHROPIC_MODEL,
            "max_tokens": 300,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        },
        {
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        },
    )
    return "".join(block.get("text", "") for block in data.get("content", [])).strip()


def _call_gemini(system, user):
    # API REST de Gemini (capa gratuita de Google AI Studio). La clave va como
    # cabecera x-goog-api-key, nunca en el código ni en el navegador.
    data = _post_json(
        f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
        {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0.7, "maxOutputTokens": 300},
        },
        {"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
    )
    cands = data.get("candidates", [])
    if not cands:
        return ""
    parts = cands[0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts).strip()


def generate(system_prompt, user_prompt, fallback, verify=None):
    """Genera texto con el LLM si hay clave; si no, devuelve el fallback.

    `fallback` es el texto determinista que ya es bueno por sí solo.
    `verify` (opcional) es una función `f(texto) -> (ok, issues)` que comprueba
    la salida contra el guard de marca antes de usarla. Si la salida no pasa
    la verificación, se descarta y se devuelve el fallback.
    """
    provider = available()
    try:
        raw = None
        if provider == "openai":
            raw = _call_openai(system_prompt, user_prompt)
        elif provider == "anthropic":
            raw = _call_anthropic(system_prompt, user_prompt)
        elif provider == "gemini":
            raw = _call_gemini(system_prompt, user_prompt)
        if raw is None:
            return fallback
        if verify is not None:
            ok, issues = verify(raw)
            if not ok:
                print(f"[llm] salida descartada por verificación {issues} -> fallback")
                return fallback
        return raw
    except Exception as exc:  # noqa: BLE001 — ante cualquier fallo, reglas
        print(f"[llm] fallback por error en {provider}: {exc}")
    return fallback
