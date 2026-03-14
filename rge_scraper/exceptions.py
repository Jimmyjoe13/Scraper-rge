"""Exceptions personnalisées pour le client API RGE."""


class RGEAPIError(Exception):
    """Exception de base pour les erreurs de l'API RGE.

    Attributes:
        message: Message d'erreur descriptif.
        status_code: Code HTTP de la réponse (si applicable).
    """

    def __init__(self, message: str, status_code: int | None = None) -> None:
        """Initialise l'exception.

        Args:
            message: Message d'erreur descriptif.
            status_code: Code HTTP de la réponse (optionnel).
        """
        super().__init__(message)
        self.message = message
        self.status_code = status_code

    def __str__(self) -> str:
        """Retourne une représentation string de l'erreur."""
        if self.status_code:
            return f"[HTTP {self.status_code}] {self.message}"
        return self.message


class RateLimitError(RGEAPIError):
    """Exception levée quand le rate limit (429) est dépassé.

    L'API ADEME autorise 10 requêtes/seconde par IP.
    """

    def __init__(self, message: str = "Rate limit dépassé") -> None:
        """Initialise l'exception avec le code 429."""
        super().__init__(message, status_code=429)


class EndpointNotFoundError(RGEAPIError):
    """Exception levée quand l'endpoint retourne 404.

    Peut indiquer une URL invalide ou un dataset indisponible.
    """

    def __init__(self, message: str = "Endpoint introuvable") -> None:
        """Initialise l'exception avec le code 404."""
        super().__init__(message, status_code=404)


class APITimeoutError(RGEAPIError):
    """Exception levée quand la requête timeout.

    Attributes:
        timeout_seconds: Durée du timeout configuré.
    """

    def __init__(self, timeout_seconds: int) -> None:
        """Initialise l'exception avec la durée du timeout.

        Args:
            timeout_seconds: Nombre de secondes avant timeout.
        """
        message = f"Timeout après {timeout_seconds}s"
        super().__init__(message)
        self.timeout_seconds = timeout_seconds
