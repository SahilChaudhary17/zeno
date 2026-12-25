"""Supported countries (AGENTS.md §3 G2, D10). Currency is always derived from the country."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Country:
    currency: str  # ISO 4217
    locale: str  # default BCP 47 locale


_EUROZONE_LOCALES = {
    "AT": "de-AT",
    "BE": "nl-BE",
    "BG": "bg-BG",
    "CY": "el-CY",
    "DE": "de-DE",
    "EE": "et-EE",
    "ES": "es-ES",
    "FI": "fi-FI",
    "FR": "fr-FR",
    "GR": "el-GR",
    "HR": "hr-HR",
    "IE": "en-IE",
    "IT": "it-IT",
    "LT": "lt-LT",
    "LU": "fr-LU",
    "LV": "lv-LV",
    "MT": "en-MT",
    "NL": "nl-NL",
    "PT": "pt-PT",
    "SI": "sl-SI",
    "SK": "sk-SK",
}

# Keyed by ISO 3166-1 alpha-2.
COUNTRIES: dict[str, Country] = {
    "US": Country("USD", "en-US"),
    "IN": Country("INR", "en-IN"),
    "GB": Country("GBP", "en-GB"),
    "CA": Country("CAD", "en-CA"),
    "AU": Country("AUD", "en-AU"),
    "SG": Country("SGD", "en-SG"),
    "AE": Country("AED", "en-AE"),
    **{code: Country("EUR", locale) for code, locale in _EUROZONE_LOCALES.items()},
}
