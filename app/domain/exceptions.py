class DomainError(Exception):
    """Base class for all application-level errors."""


class PriceProviderError(DomainError):
    """The price provider could not return a valid price."""


class PriceNotFoundError(DomainError):
    def __init__(self, ticker: str) -> None:
        super().__init__(f"No prices stored for ticker '{ticker}'")
        self.ticker = ticker


class InvalidDateRangeError(DomainError):
    def __init__(self) -> None:
        super().__init__("'date_from' must be less than or equal to 'date_to'")
