"""Per-segment transport cost with traced origin (Modelar, track M).

Pure functions plus a registry of modes. Importing this package registers the
pipeline, road, rail and ship modes; a new mode is one ``register_mode`` call.
"""

from geoinfra.costs import pipeline as _pipeline  # noqa: F401  (registers the mode)
from geoinfra.costs import road_rail as _road_rail  # noqa: F401
from geoinfra.costs import ship as _ship  # noqa: F401
from geoinfra.costs.classes import ClassTable, pipeline_capacity_classes
from geoinfra.costs.harmonize import Harmonized, Indices, harmonize, harmonize_result
from geoinfra.costs.params import load_params
from geoinfra.costs.registry import MODES, ModeSpec, compute, register_mode
from geoinfra.costs.types import CostResult, Param

__all__ = [
    "MODES",
    "ClassTable",
    "CostResult",
    "Harmonized",
    "Indices",
    "ModeSpec",
    "Param",
    "compute",
    "harmonize",
    "harmonize_result",
    "load_params",
    "pipeline_capacity_classes",
    "register_mode",
]
