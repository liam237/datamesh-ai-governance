"""Mécanisme 4 : repérer et masquer les données personnelles dans les tickets.

Les tickets du Service client contiennent un commentaire libre écrit par un agent.
Le contrat (service_client_vers_finance.yaml) interdit qu'il contienne une donnée
personnelle en clair (RGPD, article 5.1.c : minimisation) avant de partir vers la
Finance. Ce module repère ces données et produit un commentaire masqué.

Méthodes (journal de bord, « Étape 5c ») :
- A : expressions régulières simples, ce que dit le contrat (référence) ;
- B : expressions régulières + clé de contrôle (modulo 97) pour l'IBAN et le
      numéro de sécurité sociale ;
- C : recherche des prénoms et noms de l'annuaire des clients ;
- D : spaCy, modèle fr_core_news_md (entités « personne ») ;
- E : GLiNER, ÉCARTÉ : ses poids sont hébergés sur Hugging Face, inaccessible
      depuis l'environnement d'exécution (voir le journal de bord).
Les adresses sont repérées par une règle (numéro + type de voie), car spaCy n'a
pas de catégorie « adresse ».

Ce module ne lit jamais la vérité terrain. Les expressions régulières sont écrites
pour les formats réels (français et internationaux), pas pour les seules phrases
du générateur, afin de rester valables sur des tickets écrits par quelqu'un d'autre.
"""

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

import pandas as pd

FORMATTED = ["email", "telephone", "iban", "numero_securite_sociale"]
FREE = ["nom_personne", "adresse"]
TYPES = FORMATTED + FREE
MASKS = {"email": "[EMAIL]", "telephone": "[TELEPHONE]", "iban": "[IBAN]",
         "numero_securite_sociale": "[NIR]", "nom_personne": "[NOM]", "adresse": "[ADRESSE]"}


@dataclass(frozen=True)
class Hit:
    kind: str
    start: int
    end: int
    text: str


# ---------------------------------------------------------------- méthode A
SIMPLE = {
    "email": re.compile(r"\S+@\S+\.\w+"),
    "telephone": re.compile(r"\b0\d(?:[ .-]?\d{2}){4}\b"),
    "iban": re.compile(r"\bFR\d{2}(?: ?\d{4}){5} ?\d{3}\b"),
    "numero_securite_sociale": re.compile(r"\b[12] ?\d{2} ?\d{2} ?\d{2} ?\d{3} ?\d{3} ?\d{2}\b"),
}


def detect_simple(text: str) -> list[Hit]:
    return [Hit(k, m.start(), m.end(), m.group()) for k, rx in SIMPLE.items() for m in rx.finditer(text)]


# ---------------------------------------------------------------- méthode B
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
# Téléphone : national français (10 chiffres commençant par 0) ou international
# (+33, 0033, +32, +41…), séparateurs espace, point ou tiret, ou aucun.
PHONE = re.compile(r"(?<![\w+])(?:(?:\+|00)\d{2,3}[ .-]?(?:\(0\))?[ .-]?\d(?:[ .-]?\d{2}){4}"
                   r"|0[1-9](?:[ .-]?\d{2}){4})(?![\d])")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b")
NIR = re.compile(r"(?<!\d)[1-478] ?\d{2} ?(?:0[1-9]|1[0-2]|[2-9]\d) ?(?:\d{2}|2[AB]) ?\d{3} ?\d{3} ?\d{2}(?!\d)")


def iban_is_valid(raw: str) -> bool:
    """Clé de contrôle ISO 13616 : le reste de la division par 97 doit valoir 1."""
    s = raw.replace(" ", "").upper()
    if not 15 <= len(s) <= 34:
        return False
    digits = "".join(str(int(c, 36)) for c in s[4:] + s[:4])
    return int(digits) % 97 == 1


def nir_is_valid(raw: str) -> bool:
    """Clé du numéro de sécurité sociale : 97 − (13 premiers chiffres modulo 97).

    La Corse (2A, 2B) se calcule en remplaçant 2A par 19 et 2B par 18.
    """
    s = raw.replace(" ", "").upper()
    if len(s) != 15:
        return False
    body = s[:13].replace("2A", "19").replace("2B", "18")
    return body.isdigit() and s[13:].isdigit() and 97 - int(body) % 97 == int(s[13:])


def detect_formatted(text: str) -> list[Hit]:
    hits = [Hit("email", m.start(), m.end(), m.group()) for m in EMAIL.finditer(text)]
    hits += [Hit("iban", m.start(), m.end(), m.group()) for m in IBAN.finditer(text) if iban_is_valid(m.group())]
    hits += [Hit("numero_securite_sociale", m.start(), m.end(), m.group())
             for m in NIR.finditer(text) if nir_is_valid(m.group())]
    taken = [(h.start, h.end) for h in hits]
    hits += [Hit("telephone", m.start(), m.end(), m.group()) for m in PHONE.finditer(text)
             if not any(a <= m.start() < b for a, b in taken)]       # pas un morceau d'IBAN ou de NIR
    return hits


# ---------------------------------------------------------------- adresses
STREET = (r"rue|avenue|av\.?|boulevard|bd|bld|place|pl\.|chemin|ch\.|impasse|imp\.|all[ée]e|route|rte|"
          r"quai|cours|square|passage|r[ée]sidence|lotissement|hameau|voie|sentier|faubourg|fbg")
ADDRESS = re.compile(rf"\b\d{{1,4}}(?: ?(?:bis|ter|[a-dA-D]))?,? (?:{STREET})\b[^,.;\n]{{0,40}}", re.IGNORECASE)


def detect_addresses(text: str) -> list[Hit]:
    return [Hit("adresse", m.start(), m.end(), m.group().strip()) for m in ADDRESS.finditer(text)]


# ---------------------------------------------------------------- filtre « entreprise »
# Ajouté après le premier passage sur le jeu de conception (journal de bord) : un
# nom collé à un mot d'entreprise désigne une société (« Transports Bernard »,
# « Martin Logistique », « Dupont & Fils »), pas une personne. Liste générale de
# formes juridiques et de secteurs, pas seulement les pièges du générateur.
BUSINESS = {_w for _w in """sarl sas sasu sa eurl sci ets etablissements établissements groupe group société societe
cie compagnie fils frères freres associés associes logistique transports transport transporteur livraisons
services service distribution industries industrie consulting conseil boulangerie pâtisserie patisserie garage
pharmacie hôtel hotel restaurant brasserie boucherie menuiserie plomberie électricité electricite immobilier
assurances assurance banque magasin magasins boutique atelier agence cabinet laboratoire""".split()}


def _near_business(text: str, start: int, end: int) -> bool:
    before = re.findall(r"[\w&'-]+", text[max(0, start - 30):start])[-1:]
    after = re.findall(r"[\w&'-]+", text[end:end + 30])[:2]
    words = {w.lower() for w in before + after}
    return bool(words & BUSINESS) or "&" in text[end:end + 4]


# ---------------------------------------------------------------- méthode C
def _fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


class DirectoryNames:
    """Prénoms et noms connus de l'annuaire des clients.

    Le Service client, producteur des tickets, possède cet annuaire : l'utiliser
    avant de publier vers la Finance est légitime. Seuls les mots qui commencent
    par une majuscule sont comparés, pour éviter « petit » (adjectif) contre
    « Petit » (nom de famille).
    """

    WORD = re.compile(r"\b[A-ZÀ-Ý][\w'-]+")

    def __init__(self, clients: pd.DataFrame, business_filter: bool = False):
        self.business_filter = business_filter
        names = pd.concat([clients["prenom"], clients["nom"]]).dropna().astype(str)
        self.names = {_fold(n) for n in names if len(n) > 2}

    def detect(self, text: str) -> list[Hit]:
        return [Hit("nom_personne", m.start(), m.end(), m.group()) for m in self.WORD.finditer(text)
                if _fold(m.group()) in self.names
                and not (self.business_filter and _near_business(text, m.start(), m.end()))]


# ---------------------------------------------------------------- méthode D
@lru_cache(maxsize=1)
def _spacy():
    import spacy
    return spacy.load("fr_core_news_md", disable=["lemmatizer", "parser"])


def _plausible_person(ent, text: str) -> bool:
    """Filtres ajoutés après le premier passage (journal de bord) : une personne
    contient au moins un nom propre selon l'analyse grammaticale de spaCy, aucun
    chiffre, et n'est pas collée à un mot d'entreprise."""
    return (any(t.pos_ == "PROPN" for t in ent) and not any(c.isdigit() for c in ent.text)
            and not _near_business(text, ent.start_char, ent.end_char))


def detect_names_spacy(texts: list[str], filters: bool = False) -> list[list[Hit]]:
    nlp = _spacy()
    return [[Hit("nom_personne", e.start_char, e.end_char, e.text) for e in doc.ents
             if e.label_ == "PER" and (not filters or _plausible_person(e, t))]
            for doc, t in zip(nlp.pipe(texts, batch_size=256), texts)]


# ---------------------------------------------------------------- systèmes
SYSTEMS = ["A_regex_simple", "B_regex_cles", "B+C_annuaire", "B+D_spacy", "B+C_annuaire_filtre", "B+D_spacy_filtre"]
LABELS = {"A_regex_simple": "A · expressions simples (contrat)",
          "B_regex_cles": "B · expressions + clés de contrôle",
          "B+C_annuaire": "B + C · annuaire des clients",
          "B+D_spacy": "B + D · spaCy",
          "B+C_annuaire_filtre": "B + C · annuaire, filtre entreprises",
          "B+D_spacy_filtre": "B + D · spaCy, filtres"}
# Candidats au choix (versions filtrées, déclarées dans le journal), du plus simple au plus complexe.
SIMPLICITY = ["B+C_annuaire_filtre", "B+D_spacy_filtre"]


def detect(system: str, texts: list[str], clients: pd.DataFrame | None = None) -> list[list[Hit]]:
    """Données personnelles trouvées dans chaque texte par un système."""
    texts = [t if isinstance(t, str) else "" for t in texts]
    if system == "A_regex_simple":
        return [detect_simple(t) for t in texts]
    out = [detect_formatted(t) for t in texts]
    if system == "B_regex_cles":
        return out
    out = [o + detect_addresses(t) for o, t in zip(out, texts)]
    if system in ("B+C_annuaire", "B+C_annuaire_filtre"):
        directory = DirectoryNames(clients, business_filter=system.endswith("filtre"))
        return [o + directory.detect(t) for o, t in zip(out, texts)]
    if system in ("B+D_spacy", "B+D_spacy_filtre"):
        return [o + n for o, n in zip(out, detect_names_spacy(texts, filters=system.endswith("filtre")))]
    raise ValueError(system)


def mask(text: str, hits: list[Hit]) -> str:
    """Remplace chaque donnée trouvée par une étiquette ([EMAIL], [NOM]…)."""
    spans = sorted({(h.start, h.end, h.kind) for h in hits})
    merged = []
    for s, e, k in spans:                                  # fusionne les chevauchements
        if merged and s < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(e, merged[-1][1]), merged[-1][2])
        else:
            merged.append((s, e, k))
    for s, e, k in reversed(merged):
        text = text[:s] + MASKS[k] + text[e:]
    return text
