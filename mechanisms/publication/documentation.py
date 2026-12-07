"""Mécanisme 7 : documentation des produits de données par un modèle de langage.

Le modèle ne voit JAMAIS les lignes. Le code lui prépare une fiche de faits
(`fact_sheet`) ; trois méthodes rédigent la fiche de catalogue :

- A `template` : phrases toutes faites, sans IA (la référence) ;
- B : le modèle de langage seul (`prompt` prépare la consigne, l'appel se fait hors
  d'ici, voir tools/appeler_mistral.py ; `parse` lit sa réponse) ;
- C `review` : B passée au vérificateur ; une colonne dont le texte cite un fait absent
  de la fiche reprend le texte de A et part au Data Steward.

Le vérificateur (`facts`, `check`) repère les faits cités : nombres, dates, noms de
colonnes et valeurs entre guillemets, et les compare à la fiche.
"""

import json
import re
import unicodedata

import pandas as pd

MODEL = "ministral-8b-2512"            # version datée : reproductibilité
MAX_VALUES = 12                         # au-delà, on ne liste pas les valeurs
TABLE_WORDS = (20, 80)
COLUMN_MAX_WORDS = 30
JARGON = ["float64", "int64", "dtype", "nan", "null", "none", "varchar", "string", "object", "boolean",
          "timestamp", "datetime", "regex", "snake_case", "dataframe", "pandas", "sql", "json", "schema"]


# ---------------------------------------------------------------- la fiche de faits
def _kind(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s):
        return "oui/non"
    if pd.api.types.is_integer_dtype(s):
        return "nombre entier"
    if pd.api.types.is_numeric_dtype(s):
        return "nombre décimal"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "date et heure"
    parsed = pd.to_datetime(s.dropna().astype(str).head(200), errors="coerce", format="mixed")
    if len(parsed) and parsed.notna().mean() > 0.95 and s.dropna().astype(str).str.len().min() >= 8:
        return "date et heure"
    return "texte"


def _num(x) -> float | int:
    x = float(x)
    return int(x) if x.is_integer() else round(x, 2)


def column_facts(s: pd.Series, personal: bool, origin: list[str], masked: bool) -> dict:
    n = len(s)
    kind = _kind(s)
    f = {"type": kind, "pct_vides": round(100 * s.isna().mean(), 1), "nb_valeurs_distinctes": int(s.nunique())}
    if personal:
        f["donnee_personnelle"] = True
    if masked:
        f["masquee"] = True
    unique = kind == "texte" and n > 0 and s.nunique() == s.notna().sum() == n
    if unique:
        f["identifiant_unique"] = True
    if not personal and not unique:
        if kind in ("nombre entier", "nombre décimal") and s.notna().any():
            f["minimum"], f["maximum"] = _num(s.min()), _num(s.max())
        elif kind == "date et heure" and s.notna().any():
            d = pd.to_datetime(s, errors="coerce", format="mixed")
            f["premiere_date"], f["derniere_date"] = str(d.min().date()), str(d.max().date())
        if kind in ("texte", "oui/non") and 0 < s.nunique() <= MAX_VALUES:
            f["valeurs"] = sorted(map(str, s.dropna().unique()))
    if origin:
        f["origine"] = origin
    return f


def fact_sheet(name: str, df: pd.DataFrame, step: str = "", personal: tuple = (), origins: dict | None = None,
               masked: tuple = (), readers: str = "") -> dict:
    """Tout ce que le modèle a le droit de savoir sur une table. Aucune valeur de ligne personnelle."""
    origins = origins or {}
    sheet = {"table": name, "domaine": name.split(".")[0], "nb_lignes": len(df), "nb_colonnes": df.shape[1],
             "colonnes": {c: column_facts(df[c], c in personal, origins.get(c, []), c in masked) for c in df.columns}}
    if step:
        sheet["produite_par"] = step
    if readers:
        sheet["lue_par"] = readers
    return sheet


# ---------------------------------------------------------------- méthode A
def _join(values: list[str]) -> str:
    return ", ".join(values[:-1]) + " ou " + values[-1] if len(values) > 1 else values[0]


def template(sheet: dict) -> dict:
    """Méthode A : phrases toutes faites, à partir de la fiche seule."""
    table = (f"La table {sheet['table']} compte {sheet['nb_lignes']} lignes et {sheet['nb_colonnes']} colonnes.")
    if "produite_par" in sheet:
        table += f" Elle est produite par l'étape suivante : {sheet['produite_par']}"
        table += "" if table.endswith(".") else "."
    cols = {}
    for c, f in sheet["colonnes"].items():
        parts = [f["type"].capitalize() + "."]
        if f.get("identifiant_unique"):
            parts.append("Identifiant unique de la ligne.")
        if f.get("donnee_personnelle"):
            parts.append("Donnée personnelle" + (", masquée." if f.get("masquee") else "."))
        if f["pct_vides"]:
            parts.append(f"{f['pct_vides']} % de valeurs vides.")
        if "valeurs" in f:
            parts.append(f"Valeurs possibles : {_join(f['valeurs'])}.")
        elif "minimum" in f:
            parts.append(f"De {f['minimum']} à {f['maximum']}.")
        elif "premiere_date" in f:
            parts.append(f"Du {f['premiere_date']} au {f['derniere_date']}.")
        if f.get("origine"):
            parts.append(f"Vient de {_join(f['origine'])}.")
        cols[c] = " ".join(parts)
    return {"table": table, "colonnes": cols}


# ---------------------------------------------------------------- méthode B : consigne et lecture
SYSTEM = (
    "Tu rédiges la fiche de catalogue d'une table de données pour des lecteurs métier (contrôle de gestion, "
    "data stewards), en français simple. Règles strictes :\n"
    "1. N'utilise QUE les faits de la fiche fournie. N'invente aucun chiffre, aucune date, aucune valeur, "
    "aucun nom de colonne. Si un fait manque, n'en parle pas.\n"
    "2. Pas de jargon technique (pas de noms de types informatiques comme float64, varchar, NaN, null).\n"
    "3. Description de la table : 1 à 3 phrases, 20 à 80 mots, qui disent à quoi elle sert.\n"
    "4. Une description par colonne, 30 mots au plus, qui dit ce que la colonne représente.\n"
    "5. Si une colonne est une donnée personnelle, dis-le.\n"
    "Réponds uniquement en JSON : {\"table\": \"...\", \"colonnes\": {\"nom_colonne\": \"...\"}}."
)


def prompt(sheet: dict) -> list[dict]:
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": "Fiche de faits :\n" + json.dumps(sheet, ensure_ascii=False, indent=1)}]


def request(sheet: dict, ident: str) -> dict:
    """Une ligne du fichier envoyé au script d'appel : tout ce qu'il faut pour reproduire l'appel."""
    return {"id": ident, "model": MODEL, "temperature": 0, "random_seed": 42,
            "response_format": {"type": "json_object"}, "messages": prompt(sheet)}


def parse(content: str, sheet: dict) -> dict:
    """Lit la réponse du modèle ; une réponse illisible donne une fiche vide (comptée comme non couverte)."""
    try:
        d = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        m = re.search(r"\{.*\}", content or "", flags=re.S)
        try:
            d = json.loads(m.group(0)) if m else {}
        except json.JSONDecodeError:
            d = {}
    cols = d.get("colonnes") if isinstance(d.get("colonnes"), dict) else {}
    return {"table": str(d.get("table", "")),
            "colonnes": {c: str(cols.get(c, "")) for c in sheet["colonnes"]}}


# ---------------------------------------------------------------- le vérificateur
NUMBER = re.compile(r"(?<![\w.,])[-−]?\d{1,3}(?:[  ]\d{3})+(?:[.,]\d+)?(?![\w])|(?<![\w.,])[-−]?\d+(?:[.,]\d+)*(?![\w])")
DATE_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
DATE_FR = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
QUOTED = re.compile(r"[«“\"`]\s*([^«»“”\"`]{1,60}?)\s*[»”\"`]")   # pas l'apostrophe : « d'un »
IDENT = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")


def _fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()


def allowed(sheet: dict, known_columns: set) -> dict:
    """Ce que le texte a le droit de citer, tiré de la fiche."""
    nums, dates, values = {sheet["nb_lignes"], sheet["nb_colonnes"]}, set(), set()
    names = {sheet["table"], *sheet["table"].split(".")}
    cols = set(sheet["colonnes"])
    for k in ("produite_par", "lue_par"):                       # les chiffres des textes de la fiche
        nums |= {_to_float(m.group(0)) for m in NUMBER.finditer(sheet.get(k, ""))}
    for c, f in sheet["colonnes"].items():
        nums |= {f["pct_vides"], f["nb_valeurs_distinctes"]}
        for k in ("minimum", "maximum"):
            if k in f:
                nums.add(f[k])
        for k in ("premiere_date", "derniere_date"):
            if k in f:
                dates.add(f[k])
                nums.add(int(f[k][:4]))
        values |= set(f.get("valeurs", []))
        for o in f.get("origine", []):
            t, col = o.rsplit(".", 1)
            names |= {o, t, *t.split(".")}
            cols.add(col)
    return {"nums": nums, "dates": dates, "values": {_fold(v) for v in values} | {_fold(n) for n in names},
            "cols": cols, "known_cols": known_columns}


def _to_float(tok: str) -> float:
    tok = re.sub(r"[  ]", "", tok).replace("−", "-").replace(",", ".")
    if tok.count(".") > 1:                                      # numéro de version « 1.1.0 » : partie entière
        tok = tok.split(".")[0]
    return float(tok)


def _same(v: float, n: float) -> bool:
    """Même nombre, à l'arrondi d'affichage près ; un arrondi grossier (36 000 pour 35 939) n'est
    admis qu'à partir de 10 000, pour ne pas accepter 2012 à la place de 2011."""
    if abs(v - n) <= 0.051:
        return True
    if abs(n) >= 10_000 and v != 0:
        return any(v == round(n, -k) for k in range(1, len(str(int(abs(n))))))
    return False


def facts(text: str, ok: dict) -> list[tuple[str, bool]]:
    """Faits cités dans un texte et, pour chacun, s'il est présent dans la fiche."""
    out = []
    rest = text
    for m in list(DATE_ISO.finditer(text)) + list(DATE_FR.finditer(text)):
        g = m.groups()
        iso = m.group(0) if len(g[0]) == 4 else f"{g[2]}-{int(g[1]):02d}-{int(g[0]):02d}"
        out.append((m.group(0), iso in ok["dates"]))
        rest = rest.replace(m.group(0), " ")
    for m in NUMBER.finditer(rest):
        v = _to_float(m.group(0))
        good = any(_same(v, float(n)) for n in ok["nums"])
        out.append((m.group(0), good))
    for m in IDENT.finditer(text):
        tok = m.group(0)
        if tok in ok["known_cols"] or "_" in tok:
            out.append((tok, tok in ok["cols"] or _fold(tok) in ok["values"]))
    for m in QUOTED.finditer(text):
        v = m.group(1)
        if IDENT.fullmatch(v):
            continue                                            # déjà compté comme colonne
        out.append((v, _fold(v) in ok["values"] or v in ok["cols"]))
    return out


def check(doc: dict, sheet: dict, known_columns: set) -> dict:
    """Vérifie une fiche rédigée : faits cités, faits absents, longueur, jargon, couverture."""
    ok = allowed(sheet, known_columns)
    per = {"__table__": facts(doc["table"], ok), **{c: facts(t, ok) for c, t in doc["colonnes"].items()}}
    words = lambda t: len(re.findall(r"\w+", t))
    texts = [doc["table"], *doc["colonnes"].values()]
    jargon = sorted({j for t in texts for j in JARGON if re.search(rf"\b{j}\b", t, flags=re.I)})
    return {
        "faits": sum(len(v) for v in per.values()),
        "faits_absents": sum(not good for v in per.values() for _, good in v),
        "exemples_absents": [f"{k}: {tok}" for k, v in per.items() for tok, good in v if not good][:20],
        "colonnes_avec_fait_absent": [c for c, v in per.items() if c != "__table__" and any(not g for _, g in v)],
        "table_avec_fait_absent": any(not g for _, g in per["__table__"]),
        "couverture": sum(bool(t.strip()) for t in doc["colonnes"].values()) / max(1, len(doc["colonnes"])),
        "mots_table": words(doc["table"]),
        "longueur_table_ok": TABLE_WORDS[0] <= words(doc["table"]) <= TABLE_WORDS[1],
        "colonnes_trop_longues": [c for c, t in doc["colonnes"].items() if words(t) > COLUMN_MAX_WORDS],
        "jargon": jargon,
    }


def leaks(doc: dict, secrets: set[str]) -> list[str]:
    """Valeurs de lignes (données personnelles, identifiants) recopiées dans le texte."""
    text = " ".join([doc["table"], *doc["colonnes"].values()]).lower()
    tokens = set(re.findall(r"[\w.@+-]{4,}", text))
    return sorted(s for s in secrets if s.lower() in tokens)


# ---------------------------------------------------------------- méthode C
def review(llm_doc: dict, sheet: dict, known_columns: set) -> dict:
    """Méthode C : ce qui contient un fait absent de la fiche est remplacé par A et part au Data Steward."""
    a = template(sheet)
    rep = check(llm_doc, sheet, known_columns)
    cols, to_steward = {}, []
    for c, t in llm_doc["colonnes"].items():
        if not t.strip() or c in rep["colonnes_avec_fait_absent"] or len(t.split()) > COLUMN_MAX_WORDS:
            cols[c] = a["colonnes"][c]
            to_steward.append(c)
        else:
            cols[c] = t
    table = llm_doc["table"]
    if not table.strip() or rep["table_avec_fait_absent"]:
        table = a["table"]
        to_steward.append("__table__")
    return {"table": table, "colonnes": cols, "a_valider_par_le_data_steward": to_steward,
            "statut": "brouillon, en attente de validation du Data Steward"}
