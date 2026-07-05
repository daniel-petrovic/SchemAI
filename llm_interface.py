import subprocess
import json
import urllib.request
import os
import shutil


OPencode_BIN = shutil.which("opencode") or "opencode"
OPencode_SERVER = os.environ.get("OPencode_SERVER", "http://localhost:4096")


_PROMPT_TEMPLATE = """You are an expert electronics engineer. Analyze this circuit schematic and explain what it does.

{circuit_data}

Focus on:
1. The main ICs and their roles
2. Power supply topology
3. Key interface circuits
4. Any potential issues or interesting design choices

Be concise but thorough. Answer in plain text."""


def _server_available() -> bool:
    try:
        req = urllib.request.Request(f"{OPencode_SERVER}/global/health")
        resp = urllib.request.urlopen(req, timeout=2)
        return json.loads(resp.read()).get("healthy") is True
    except Exception:
        return False


def _ask_via_server(prompt: str) -> str:
    session = json.loads(
        urllib.request.urlopen(
            urllib.request.Request(
                f"{OPencode_SERVER}/session",
                method="POST",
                headers={"Content-Type": "application/json"},
                data=b"{}",
            )
        ).read()
    )
    sid = session["id"]
    body = json.dumps({
        "parts": [{"type": "content", "content": prompt}]
    }).encode()
    resp = urllib.request.urlopen(
        urllib.request.Request(
            f"{OPencode_SERVER}/session/{sid}/message",
            method="POST",
            headers={"Content-Type": "application/json"},
            data=body,
        ),
        timeout=180,
    )
    result = json.loads(resp.read())
    text = "".join(
        p.get("text", "")
        for p in result.get("parts", [])
        if p.get("type") == "text"
    )
    return text


def _ask_via_cli(prompt: str) -> str:
    result = subprocess.run(
        [OPencode_BIN, "run", prompt],
        capture_output=True,
        text=True,
        timeout=180,
    )
    return result.stdout.strip()


def explain(circuit_data: str, question: str = "") -> str:
    if question:
        prompt = _PROMPT_TEMPLATE.format(circuit_data=circuit_data)
        prompt += f"\n\nAdditional question: {question}"
    else:
        prompt = _PROMPT_TEMPLATE.format(circuit_data=circuit_data)

    if _server_available():
        try:
            return _ask_via_server(prompt) or _ask_via_cli(prompt)
        except Exception:
            return _ask_via_cli(prompt)
    else:
        return _ask_via_cli(prompt)
