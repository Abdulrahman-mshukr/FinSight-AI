from __future__ import annotations

from .contracts import ResourceUsage, UsageEstimate


def estimate_resource_usage(usage: ResourceUsage, *, electricity_tariff_per_kwh: float | None = None,
                            currency: str | None = None) -> UsageEstimate:
    """Derive optional energy/cost only from explicitly supplied measurements and tariff."""
    if electricity_tariff_per_kwh is not None:
        if electricity_tariff_per_kwh < 0 or not currency or len(currency) != 3 or not currency.isalpha() or currency.upper() != currency:
            raise ValueError("a non-negative tariff and uppercase ISO currency are required")
    energy_kwh = None
    energy_cost = None
    if usage.average_power_watts is not None:
        energy_kwh = usage.average_power_watts * (usage.duration_ms / 3_600_000.0) / 1000.0
        if electricity_tariff_per_kwh is not None:
            energy_cost = energy_kwh * electricity_tariff_per_kwh
    total = None if usage.input_tokens is None and usage.output_tokens is None else (usage.input_tokens or 0) + (usage.output_tokens or 0)
    return UsageEstimate(duration_ms=usage.duration_ms, input_tokens=usage.input_tokens,
                         output_tokens=usage.output_tokens, total_tokens=total,
                         peak_memory_mb=usage.peak_memory_mb, average_cpu_percent=usage.average_cpu_percent,
                         energy_kwh=energy_kwh, external_api_cost=0, energy_cost=energy_cost,
                         currency=currency if energy_cost is not None else None)
