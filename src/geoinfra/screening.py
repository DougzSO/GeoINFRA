"""Screening classification of HYPOTHETICAL corridors (not a feasibility result)."""

from __future__ import annotations

from collections.abc import Mapping

from geoinfra.parameters import default_value

SCREENING_PASS = "SCREENING_PASS"
RESTRICTED = "RESTRICTED"
REJECTED = "REJECTED"
INSUFFICIENT_DATA = "INSUFFICIENT_DATA"

# Lei 15.190/2025, Anexo: new pipelines outside the Amazônia biome (art. 43, I:
# consultation trigger, not an exclusion). Constitutional challenges are pending.
TI_QUILOMBOLA_KM = float(default_value("regra.entorno_duto"))
UNKNOWN_SHARE_LIMIT = 0.05


def classify(metrics: Mapping[str, float]) -> tuple[str, list[str]]:
    """Return the class and every reason that applies.

    Historical rule of Lote 8C, kept to reproduce it. New corridor versions use
    :func:`assess`: with the transport mode undefined, distance does not classify.

    ``metrics`` needs ``length_km``, ``km_group_a``, ``km_group_b``,
    ``km_mining_concession``, ``km_unknown`` and ``distance_ti_quilombola_km``.
    A missing key raises: an unevaluated criterion must never count as passed.
    """
    reasons: list[str] = []
    rejected = metrics["km_group_a"] > 0
    if rejected:
        reasons.append("cruza exclusão obrigatória (grupo A)")
    insufficient = metrics["km_unknown"] > UNKNOWN_SHARE_LIMIT * metrics["length_km"]
    if insufficient:
        reasons.append("uso do solo desconhecido em parte relevante do traçado")
    restricted = False
    if metrics["km_group_b"] > 0:
        restricted = True
        reasons.append("cruza área de forte restrição (grupo B)")
    if metrics["distance_ti_quilombola_km"] <= TI_QUILOMBOLA_KM:
        restricted = True
        reasons.append("a 5 km ou menos de terra indígena ou quilombola")
    if metrics["km_mining_concession"] > 0:
        restricted = True
        reasons.append("cruza concessão de lavra ou licenciamento mineral")
    if rejected:
        return REJECTED, reasons
    if insufficient:
        return INSUFFICIENT_DATA, reasons
    if restricted:
        return RESTRICTED, reasons
    return SCREENING_PASS, reasons


# Lote 8D: same geometries as 8C, reasons separated by nature (ADR-0008).
NO_CONFLICT = "NO_CONFLICT"
REQUIRES_ASSESSMENT = "REQUIRES_ASSESSMENT"
EXCLUSION_HIT = "INCOMPATIBLE"

CLASSIFICATION_LABELS = {
    NO_CONFLICT: "Sem conflito identificado nesta triagem",
    REQUIRES_ASSESSMENT: "Requer avaliação específica",
    EXCLUSION_HIT: "Incompatível com critério de exclusão",
    INSUFFICIENT_DATA: "Dados insuficientes",
}
CATEGORY_LABELS = {
    "exclusion": "Exclusão documentada",
    "consultation": "Gatilho de manifestação ou consulta",
    "condition": "Condicionante ambiental ou territorial",
    "technical": "Interferência operacional ou técnica",
}
APP_TEXT = (
    "Sobreposição com geometria de APP declarada no CAR — situação de validação "
    "não confirmada."
)

# (metric, category, short label, sentence). Order is the display order.
# Heritage records are absent on purpose: per-corridor results could locate them.
CRITERIA = (
    ("km_uc_protecao_integral", "exclusion", "UC de proteção integral",
     "Cruza unidade de conservação de proteção integral."),
    ("km_uc_us_outras", "consultation", "UC de uso sustentável",
     "Cruza unidade de conservação de uso sustentável (exceto APA)."),
    ("km_zona_amortecimento", "consultation", "Zona de amortecimento",
     "Cruza zona de amortecimento de unidade estadual."),
    ("km_terra_indigena", "consultation", "Terra indígena",
     "Sobrepõe terra indígena."),
    ("km_quilombola", "consultation", "Território quilombola",
     "Sobrepõe território quilombola."),
    ("km_rppn", "condition", "RPPN",
     "Cruza RPPN, cujo regime admite apenas pesquisa e visitação."),
    ("km_uc_mona_rvs", "condition", "Monumento natural ou refúgio",
     "Cruza monumento natural ou refúgio de vida silvestre."),
    ("km_uc_apa", "condition", "APA", "Cruza área de proteção ambiental (APA)."),
    ("app_car_km", "condition", "APP declarada (CAR)", APP_TEXT),
    ("km_mangue", "condition", "Manguezal", "Cruza manguezal mapeado."),
    ("km_vegetacao_nativa", "condition", "Mata nativa",
     "Cruza mata nativa mapeada; estágio sucessional não verificado."),
    ("km_vegetacao_inicial", "condition", "Mata em regeneração",
     "Cruza mata em estágio inicial mapeada."),
    ("km_min_titulo_producao", "technical", "Título minerário",
     "Cruza concessão de lavra, licenciamento ou garimpo."),
    ("km_min_requerimento_lavra", "technical", "Requerimento de lavra",
     "Cruza requerimento de lavra ou de licenciamento mineral."),
)  # fmt: skip


def assess(metrics: Mapping[str, float]) -> tuple[str, list[dict]]:
    """Lote 8D class and reasons. A missing metric raises ``KeyError``.

    Distance to indigenous or quilombola land does not classify: the 5 km of
    Lei 15.190/2025 depends on the project type, still undefined here.
    """
    reasons = [
        {
            "metric": metric,
            "category": category,
            "short": short,
            "text": text,
            "km": round(metrics[metric], 3),
        }
        for metric, category, short, text in CRITERIA
        if metrics[metric] > 0
    ]
    if any(r["category"] == "exclusion" for r in reasons):
        return EXCLUSION_HIT, reasons
    if metrics["km_uso_desconhecido"] > UNKNOWN_SHARE_LIMIT * metrics["length_km"]:
        return INSUFFICIENT_DATA, reasons
    return (REQUIRES_ASSESSMENT if reasons else NO_CONFLICT), reasons
