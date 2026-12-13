"""Compare local translation models on game dialogue: quality side by side,
plus latency. Starts llama-server for each GGUF on 127.0.0.1.

    python tools/bakeoff_llm.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

SERVER = ROOT / "runtime" / "llama" / "llama-server.exe"
MODELS = {
    "hymt": ROOT / "models" / "llm" / "HY-MT1.5-1.8B-Q4_K_M.gguf",
    "typhoon": ROOT / "models" / "llm" / "typhoon-translate1.5-4b-q4_k_m.gguf",
}
PROMPTS = {
    "hymt": "Translate the following segment into Thai, without additional explanation.\n\n{text}",
    "typhoon": "Translate the following text into Thai.\n\n{text}",
}
SENTENCES = [
    "My clothes... I seem to keep misplacing them...",
    "You don't happen to have seen anything Suspicious... right?",
    "Putting her clothes back on correctly should help lower her Suspicion.",
    "(Crap, I might've given myself away.)",
    "I have some free time before sleeping...",
    "My clothes are definitely being moved around...",
    "I'm sure he has a reasonable explanation for what's happening...",
    "As your heart rate increases, you feel yourself being dragged away from this moment.",
    "Stop going into my room, pervert.",
    "Until your next rent payment, you will experience a deduction in coins earned from filming sessions.",
    "I'm just trying to figure the best way to remove the stains from the living room furniture.",
    "Exchange your PeepTube points for regular currency! The exchange rate will improve as you increase your access level.",
    "Explain yourself", "Don't", "Purchase", "Comfy sheets", "Disarming presence", "Innocent facade",
    "Muscle memory", "Pity speech", "Requirements met", "Show purchased", "In transit:", "Condom", "Cum gum",
    "Numbing chapstick", "Sleeping salts", "Suspicious lotion", "Stabilizer", "4 Dexterity", "Balance: 6,160P", "Buy?",
    "Your breasts are so soft... don't stop.",
    "I'm so horny right now, I can't hold back anymore.",
]


def ask(port: int, content: str) -> str:
    body = json.dumps({
        "messages": [{"role": "user", "content": content}],
        "temperature": 0, "max_tokens": 200,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"].strip()


def run_llm(name: str, port: int) -> dict:
    proc = subprocess.Popen(
        [str(SERVER), "-m", str(MODELS[name]), "--host", "127.0.0.1", "--port", str(port), "-ngl", "99", "-c", "2048"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(240):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1)
                break
            except OSError:
                time.sleep(0.5)
        ask(port, PROMPTS[name].format(text="Hello."))
        out, times = [], []
        for s in SENTENCES:
            t = time.perf_counter()
            out.append(ask(port, PROMPTS[name].format(text=s)))
            times.append((time.perf_counter() - t) * 1000)
        return {"out": out, "times": times}
    finally:
        proc.terminate()
        proc.wait(timeout=20)


def run_nllb() -> dict:
    from gametrans.textprep import prepare
    from gametrans.translate_fast import NllbCTranslator

    tr = NllbCTranslator(model_dir=str(ROOT / "models" / "fast" / "nllb200-600m-int8"))
    tr.translate(["Hello."])
    out, times = [], []
    for s in SENTENCES:
        t = time.perf_counter()
        p = prepare(s, {})
        out.append(p.restore(tr.translate([p.text])[0]))
        times.append((time.perf_counter() - t) * 1000)
    return {"out": out, "times": times}


def main() -> None:
    results = {"nllb": run_nllb()}
    for i, name in enumerate(MODELS):
        results[name] = run_llm(name, 8091 + i)
    for i, s in enumerate(SENTENCES):
        print(f"\nEN  {s}")
        for name, r in results.items():
            print(f"  {name:8s} {r['times'][i]:5.0f}ms  {r['out'][i]}")
    for name, r in results.items():
        ts = sorted(r["times"])
        print(f"{name}: p50={ts[len(ts) // 2]:.0f}ms p95={ts[int(len(ts) * .95)]:.0f}ms")


if __name__ == "__main__":
    main()
