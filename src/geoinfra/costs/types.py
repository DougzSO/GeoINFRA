"""Value objects of the cost engine. Pure data; no I/O."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

ORIGINS = ("LITERATURA", "HIPÓTESE", "USUÁRIO", "OBSERVADO")
NOT_INCLUDED = "não incluído"
FLAG_OUT_OF_DOMAIN = "fora do domínio da fonte"
ENVELOPE_LABEL = "envelope de estudos, não intervalo de confiança"


@dataclass(frozen=True)
class Param:
    """One traceable parameter. ``value`` None means "no source": never zero."""

    id: str
    value: float | None
    unit: str
    origin: str
    source_ref: str
    base_year: int | None = None
    currency: str | None = None
    note: str = ""
    lower_bound: float | None = None
    upper_bound: float | None = None
    source_url: str | None = None

    def __post_init__(self) -> None:
        if self.origin not in ORIGINS:
            raise ValueError(f"{self.id}: origin must be one of {ORIGINS}.")

    def with_user_value(self, value: float) -> Param:
        """A user edit: same parameter, origin becomes USUÁRIO (ADR-0023)."""
        return replace(self, value=value, origin="USUÁRIO")

    def require(self) -> float:
        if self.value is None:
            raise ValueError(f"{self.id}: no value ({NOT_INCLUDED}).")
        return self.value


@dataclass(frozen=True)
class CostResult:
    """Annual cost of one mode on its original monetary basis.

    ``items`` maps a component to its annual cost, or None when it is not
    included (printed as "não incluído"). ``annual_total`` sums only the
    included components, so it is partial whenever ``not_included`` is non-empty.
    """

    mode: str
    variant: str | None
    annual_t: float
    distance_km: float
    currency: str
    base_year: int | None
    annual_total: float
    items: dict[str, float | None]
    not_included: tuple[str, ...]
    flags: tuple[str, ...] = ()
    info: tuple[str, ...] = ()
    labels: tuple[str, ...] = ()
    origins: dict[str, str] = field(default_factory=dict)
    capex: float | None = None

    @property
    def complete(self) -> bool:
        return not self.not_included

    @property
    def seal(self) -> tuple[str, ...]:
        """ADR-0023 seal: LITERATURA and/or HIPÓTESE if any such parameter entered."""
        return tuple(
            o for o in ("LITERATURA", "HIPÓTESE") if o in self.origins.values()
        )

    @property
    def lcot(self) -> float:
        """Currency per tonne delivered, partial when ``complete`` is False."""
        return self.annual_total / self.annual_t
