"""Mécanisme 8 : le lignage, d'où vient chaque chiffre et ce qu'il devient.

Décidé à l'étape 7b (journal de bord). Le lignage n'est pas de l'IA : c'est de
l'automatisation déterministe, qui rend les autres mécanismes auditables.

1. Chaque étape du pipeline produit un événement au format standard OpenLineage
   (spécification 2-0-2, Linux Foundation) : « j'ai lu ceci, j'ai produit cela »,
   avec le lignage colonne par colonne (facette columnLineage 1-2-0).
2. Pour les étapes écrites en SQL, ce lignage est DÉDUIT automatiquement de la
   requête avec sqlglot ; pour les autres, il est déclaré par l'étape.
3. Le graphe des colonnes permet : de remonter à la source d'un chiffre, d'évaluer
   l'impact d'un changement de colonne, de prouver qu'aucune donnée personnelle
   n'atteint la Finance sans masquage, et de mesurer la couverture.
"""

import uuid
from collections import defaultdict
from datetime import datetime, timezone

import sqlglot
from sqlglot import exp
from sqlglot.lineage import lineage as sql_lineage

from mechanisms.publication.finance_reporting import NAMESPACE, Step, table_name

PRODUCER = "https://github.com/liam237/datamesh-ai-governance"
SPEC = "https://openlineage.io/spec/2-0-2/OpenLineage.json#/$defs/RunEvent"
COLUMN_FACET = "https://openlineage.io/spec/facets/1-2-0/ColumnLineageDatasetFacet.json#/$defs/ColumnLineageDatasetFacet"
SCHEMA_FACET = "https://openlineage.io/spec/facets/1-2-0/SchemaDatasetFacet.json#/$defs/SchemaDatasetFacet"
SQL_FACET = "https://openlineage.io/spec/facets/1-1-0/SQLJobFacet.json#/$defs/SQLJobFacet"
AGGREGATES = (exp.Sum, exp.Count, exp.Avg, exp.Min, exp.Max)


def _dataset_of(table: str, inputs: list[str]) -> str:
    return {table_name(d): d for d in inputs}.get(table, table)


def sql_column_lineage(sql: str, inputs: list[str], schema: dict) -> dict:
    """{colonne de sortie: [(entrée, colonne, sous-type, masquage)]}, déduit de la requête.

    Dépendances DIRECTES : les colonnes qui produisent la valeur (via sqlglot.lineage).
    Dépendances INDIRECTES : les colonnes des filtres, regroupements et jointures,
    qui ne produisent pas la valeur mais décident quelles lignes comptent.
    """
    tree = sqlglot.parse_one(sql, dialect="duckdb")
    out = {}
    for proj in tree.selects:
        name = proj.alias_or_name
        deps = []
        node = sql_lineage(name, sql, schema=schema, dialect="duckdb")
        agg = bool(proj.find(*AGGREGATES))
        for leaf in node.walk():
            if leaf.downstream:
                continue
            src = leaf.expression
            if "." in leaf.name:                 # « alias.colonne » : la table vient de la source du nœud
                col = leaf.name.rsplit(".", 1)[1]
                table = src.name if isinstance(src, exp.Table) else leaf.name.rsplit(".", 1)[0]
            elif isinstance(src, exp.Table):
                table, col = src.name, "*"
            else:
                continue
            deps.append((_dataset_of(table, inputs), col, "AGGREGATION" if agg else
                         ("IDENTITY" if isinstance(proj, exp.Column) or
                          (isinstance(proj, exp.Alias) and isinstance(proj.this, exp.Column)) else "TRANSFORMATION"),
                         False))
        if not deps and proj.find(exp.Count):            # COUNT(*) : dépend des lignes de la table
            for t in tree.find_all(exp.Table):
                deps.append((_dataset_of(t.name, inputs), "*", "AGGREGATION", False))
        out[name] = sorted(set(deps))
    alias = {t.alias_or_name: t.name for t in tree.find_all(exp.Table)}
    indirect = []
    for kind, clause in (("FILTER", tree.args.get("where")), ("GROUP_BY", tree.args.get("group")),
                         ("JOIN", tree.args.get("joins"))):
        nodes = clause if isinstance(clause, list) else [clause]
        for n in nodes:
            if n is None:
                continue
            for c in n.find_all(exp.Column):
                if c.table:
                    indirect.append((_dataset_of(alias.get(c.table, c.table), inputs), c.name, kind))
    out["__indirect__"] = sorted(set(indirect))
    return out


def column_lineage(step: Step, schema: dict) -> dict:
    """Lignage colonne par colonne de chaque sortie d'une étape."""
    res = {}
    for o in step.outputs:
        if o in step.sql:
            res[o] = sql_column_lineage(step.sql[o], step.inputs, schema)
        else:
            res[o] = {**step.columns.get(o, {}), "__indirect__": list(step.indirect.get(o, []))}
    return res


def event(step: Step, lineage: dict, schemas: dict, when: datetime | None = None) -> dict:
    """Un événement OpenLineage (RunEvent, eventType COMPLETE) pour une étape."""
    when = when or datetime.now(timezone.utc)
    facet = lambda url, **kw: {"_producer": PRODUCER, "_schemaURL": url, **kw}

    def schema_facet(ds):
        return facet(SCHEMA_FACET, fields=[{"name": c} for c in schemas.get(ds, [])])

    outputs = []
    for o in step.outputs:
        fields = {}
        indirect = lineage[o].get("__indirect__", [])
        for col, deps in lineage[o].items():
            if col == "__indirect__":
                continue
            items = [{"namespace": NAMESPACE, "name": ds, "field": c,
                      "transformations": [{"type": "DIRECT", "subtype": sub, "masking": masked}]}
                     for ds, c, sub, masked in deps]
            items += [{"namespace": NAMESPACE, "name": ds, "field": c,
                       "transformations": [{"type": "INDIRECT", "subtype": sub}]} for ds, c, sub in indirect]
            fields[col] = {"inputFields": items}
        outputs.append({"namespace": NAMESPACE, "name": o, "facets": {
            "schema": schema_facet(o), "columnLineage": facet(COLUMN_FACET, fields=fields)}})
    job_facets = {"sql": facet(SQL_FACET, query=next(iter(step.sql.values())).strip())} if step.sql else {}
    run_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{NAMESPACE}/{step.job}/{when.date()}"))
    return {"eventType": "COMPLETE", "eventTime": when.isoformat(), "producer": PRODUCER, "schemaURL": SPEC,
            "run": {"runId": run_id}, "job": {"namespace": NAMESPACE, "name": step.job, "facets": job_facets},
            "inputs": [{"namespace": NAMESPACE, "name": i, "facets": {"schema": schema_facet(i)}} for i in step.inputs],
            "outputs": outputs}


class ColumnGraph:
    """Graphe des colonnes reconstruit à partir des événements OpenLineage."""

    def __init__(self, events: list[dict]):
        self.parents = defaultdict(set)       # (ds, col) -> {(ds, col, type, subtype, masking)}
        self.children = defaultdict(set)
        self.datasets = set()
        for ev in events:
            for i in ev["inputs"]:
                self.datasets.add(i["name"])
            for o in ev["outputs"]:
                self.datasets.add(o["name"])
                for col, f in o["facets"]["columnLineage"]["fields"].items():
                    for inp in f["inputFields"]:
                        t = inp["transformations"][0]
                        self.parents[(o["name"], col)].add((inp["name"], inp["field"], t["type"], t.get("subtype"),
                                                            bool(t.get("masking", False))))
                        self.children[(inp["name"], inp["field"])].add((o["name"], col, t["type"], t.get("subtype"),
                                                                        bool(t.get("masking", False))))

    def _parents(self, node: tuple) -> set:
        """Parents d'une colonne. Pour « * » (toutes les lignes, par exemple COUNT(*)), on remonte
        par les colonnes de la table : la table dépend des lignes de ses propres sources."""
        if node[1] == "*" and node not in self.parents:
            return {p for (d, c), ps in self.parents.items() if d == node[0] for p in ps}
        return self.parents.get(node, set())

    def sources(self, ds: str, col: str, direct_only: bool = True) -> set:
        """Colonnes d'origine (sans parent) d'une colonne."""
        seen, stack, out = set(), [(ds, col)], set()
        while stack:
            node = stack.pop()
            parents = [p for p in self._parents(node) if not direct_only or p[2] == "DIRECT"]
            if not parents and node != (ds, col):
                out.add(node)
            for p in parents:
                if (p[0], p[1]) not in seen:
                    seen.add((p[0], p[1]))
                    stack.append((p[0], p[1]))
        return out

    def impact(self, ds: str, col: str, direct_only: bool = False) -> set:
        """Colonnes en aval touchées si (ds, col) change.

        direct_only=True : seulement celles dont la VALEUR est calculée à partir de la colonne ;
        sinon aussi celles dont les LIGNES retenues dépendent d'elle (filtre, jointure, quarantaine).
        """
        seen, stack = set(), [(ds, col)] + ([] if direct_only else [(ds, "*")])
        while stack:
            node = stack.pop()
            for ch in self.children.get(node, ()):
                if direct_only and ch[2] != "DIRECT":
                    continue
                if (ch[0], ch[1]) not in seen:
                    seen.add((ch[0], ch[1]))
                    stack.append((ch[0], ch[1]))
        return seen

    def unmasked_paths(self, ds: str, col: str, targets: set) -> list[list]:
        """Chemins DIRECTS d'une colonne personnelle vers un produit visible par la Finance sans aucun masquage."""
        bad = []

        def walk(node, path, masked):
            for ch in self.children.get(node, ()):
                if ch[2] != "DIRECT":
                    continue
                step = path + [(ch[0], ch[1])]
                m = masked or ch[4]
                if ch[0] in targets and not m:
                    bad.append(step)
                walk((ch[0], ch[1]), step, m)

        walk((ds, col), [(ds, col)], False)
        return bad
