from ..schemas import Currency

# Placeholder magnitudes so demo numbers are not absurd in each currency (e.g. 45 JPY for a tour).
# These are NOT exchange rates, are never applied to provider data, and every demo result is
# labelled Freshness.DEMO with a warning that prices are illustrative.
DEMO_PRICE_SCALE = {
    Currency.USD: 1.0,
    Currency.EUR: 1.0,
    Currency.GBP: 1.0,
    Currency.AUD: 1.5,
    Currency.CAD: 1.4,
    Currency.SGD: 1.4,
    Currency.INR: 80.0,
    Currency.JPY: 150.0,
}

DEMO_PRICE_WARNING = "Demo prices are illustrative placeholders, not quotes or currency conversions."


def demo_amount(base: float, currency: Currency) -> float:
    return round(base * DEMO_PRICE_SCALE.get(currency, 1.0), 2)
