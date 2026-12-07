"""Appelle l'API de Mistral pour chaque consigne du mécanisme 7 (à lancer sur le PC de William).

Pourquoi ici et pas dans le pipeline : l'API n'est pas joignable depuis l'environnement
de travail. Le script n'utilise que la bibliothèque standard de Python : rien à installer.

La clé n'est JAMAIS écrite en clair sur le disque : on lance le script à travers SOPS,
qui déchiffre cles.chiffre.env en mémoire et passe la clé comme variable d'environnement :

    sops exec-env cles.chiffre.env "python tools/appeler_mistral.py results/documentation/conception/consignes.jsonl"

Test de la clé seule (une question très courte) :

    sops exec-env cles.chiffre.env "python tools/appeler_mistral.py --test"

Chaque consigne est envoyée DEUX fois (mesure de reproductibilité). Les réponses vont
dans reponses.jsonl, à côté du fichier de consignes ; si le script est interrompu, on
le relance : il reprend où il s'était arrêté.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://api.mistral.ai/v1/chat/completions"
CALLS = 2
PAUSE = 1.2          # plan gratuit : 1 requête par seconde


def call(body: dict, key: str) -> tuple[dict, float]:
    data = json.dumps({k: v for k, v in body.items() if k != "id"}).encode("utf-8")
    req = urllib.request.Request(URL, data=data, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "Accept": "application/json"})
    for attempt in range(6):
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8")), time.perf_counter() - start
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:300]
            if e.code in (429, 500, 502, 503) and attempt < 5:
                wait = 2 ** attempt * 2
                print(f"  code {e.code}, nouvel essai dans {wait} s")
                time.sleep(wait)
                continue
            if e.code == 401:
                sys.exit("Clé refusée (401) : vérifiez MISTRAL_API_KEY dans cles.chiffre.env.")
            sys.exit(f"Erreur {e.code} de l'API : {msg}")
        except urllib.error.URLError as e:
            sys.exit(f"API injoignable : {e.reason}. Connexion internet ?")
    sys.exit("Trop d'échecs successifs.")


def main(argv: list[str]) -> int:
    key = os.environ.get("MISTRAL_API_KEY", "").strip()
    if not key:
        sys.exit("MISTRAL_API_KEY absente. Lancez le script avec : sops exec-env cles.chiffre.env \"python ...\"")
    if argv[:1] == ["--test"]:
        body = {"model": "ministral-8b-2512", "temperature": 0,
                "messages": [{"role": "user", "content": "Réponds seulement : bonjour."}]}
        r, s = call(body, key)
        print(f"OK en {s:.1f} s, le modèle répond : {r['choices'][0]['message']['content']!r}")
        return 0
    if not argv:
        sys.exit(__doc__)
    src = Path(argv[0])
    out = src.with_name("reponses.jsonl")
    requests = [json.loads(line) for line in src.read_text(encoding="utf-8").splitlines() if line.strip()]
    done = set()
    if out.exists():
        done = {(r["id"], r["appel"]) for r in map(json.loads, out.read_text(encoding="utf-8").splitlines())}
    todo = [(q, n) for q in requests for n in range(1, CALLS + 1) if (q["id"], n) not in done]
    print(f"{len(requests)} consignes, {len(todo)} appels à faire ({len(done)} déjà faits).")
    with open(out, "a", encoding="utf-8") as f:
        for i, (q, n) in enumerate(todo, 1):
            r, s = call(q, key)
            usage = r.get("usage", {})
            f.write(json.dumps({"id": q["id"], "appel": n, "modele": r.get("model"),
                                "contenu": r["choices"][0]["message"]["content"],
                                "jetons_entree": usage.get("prompt_tokens"),
                                "jetons_sortie": usage.get("completion_tokens"),
                                "secondes": round(s, 2)}, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{i}/{len(todo)}] {q['id']} (appel {n}) : {s:.1f} s")
            time.sleep(PAUSE)
    print(f"Terminé : {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
