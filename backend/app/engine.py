"""Unit conversion and regulatory comparison. Never invents values; missing data is never zero."""
from datetime import date
from decimal import Decimal
TO_MG_PER_KG = {"mg/kg": Decimal(1), "ug/g": Decimal(1), "µg/g": Decimal(1), "ppm": Decimal(1),
                "ug/kg": Decimal("0.001"), "µg/kg": Decimal("0.001"), "ng/g": Decimal("0.001"), "ppb": Decimal("0.001"),
                "g/kg": Decimal(1000)}
def to_mg_per_kg(value, unit: str) -> Decimal:
    if unit not in TO_MG_PER_KG: raise ValueError(f"Unsupported unit: {unit}")
    return Decimal(str(value)) * TO_MG_PER_KG[unit]

def applicable_limit(limits, substance, category, jurisdiction, on: date, arsenic_form=None):
    c = [l for l in limits if l.substance == substance and l.food_category == category and l.jurisdiction == jurisdiction
         and l.effective_date <= on and (l.superseded_on is None or on < l.superseded_on)
         and (substance != "As" or l.arsenic_form == arsenic_form)]
    return max(c, key=lambda l: l.effective_date) if c else None

def compare(measurement, report_status: str, limit):
    """Returns (category, plain-language note). measurement None => not tested."""
    if measurement is None: return "not_tested", "Not tested in this report."
    if report_status != "verified": return "inconclusive", "Report is not verified; result is not used for a safety comparison."
    if limit is None: return "insufficient_information", "No applicable regulatory limit on record for this date, jurisdiction and food category."
    m, lim = to_mg_per_kg(measurement.value, measurement.unit), Decimal(str(limit.limit_mg_per_kg))
    if limit.arsenic_form == "inorganic" and measurement.arsenic_form != "inorganic":
        if m <= lim: return "within_limit", "Total arsenic is at or below the inorganic limit, so inorganic arsenic is too."
        return "inconclusive", "Total arsenic exceeds the inorganic-arsenic limit; inorganic arsenic was not measured separately."
    if m > lim: return "above_limit", "Measured value is above the applicable limit."
    return "within_limit", "Within the applicable limit. This does not mean zero health risk."
