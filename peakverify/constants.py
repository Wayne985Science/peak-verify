"""Exact SI and IAU definitions as strings, with explicit dataset selection."""
from .units import convert

SOURCES = {
    "SI-2019": "https://www.bipm.org/en/measurement-units/si-defining-constants",
    "IAU-2012-B2": "https://www.iau.org/static/resolutions/IAU2012_English.pdf#page=3",
}
EDITION = "SI-2019"
DATASETS = {EDITION: {
    "dnu_Cs": ("9192631770", "Hz"),
    "c": ("299792458", "m/s"),
    "h": ("6.62607015e-34", "J*s"),
    "e": ("1.602176634e-19", "C"),
    "k": ("1.380649e-23", "J/K"),
    "N_A": ("6.02214076e23", "1/mol"),
    "K_cd": ("683", "cd*sr/W"),  # sr dimensionless, for radiation at 540 THz
}, "IAU-2012-B2": {"au": ("149597870700", "m")}}


def constant(symbol, *, edition=EDITION, unit=None):
    try:
        value, original = DATASETS[edition][symbol]
    except KeyError as exc:
        raise ValueError("unknown constant or dataset version") from exc
    return dict(symbol=symbol, definition=value, definition_unit=original,
                value=str(convert(value, original, unit or original)), unit=unit or original,
                edition=edition, source=SOURCES[edition], exact_definition=True)
