"""Schreibende Aufrufe nur von der eigenen Oberfläche annehmen, nicht von fremden Webseiten im selben Browser."""
from urllib.parse import urlsplit

from starlette.datastructures import Headers

from analysis import config

READING = ("GET", "HEAD", "OPTIONS")


def is_foreign(method: str, headers: Headers) -> bool:
    """True, wenn der Browser den Aufruf einer anderen Seite zuordnet. Programme ohne diese Kopfzeilen (z. B. curl) sind erlaubt."""
    if method in READING:
        return False
    site = headers.get("sec-fetch-site")
    if site:   # aktuelle Browser, bei https und localhost
        return site not in ("same-origin", "none")
    origin = headers.get("origin")
    if origin is None:
        return False
    # Ohne https fehlt Sec-Fetch-Site: Herkunft mit der eigenen Adresse vergleichen, auch hinter einem Proxy
    own = {headers.get("host"), headers.get("x-forwarded-host"), urlsplit(config.PUBLIC_URL).netloc} - {None, ""}
    return urlsplit(origin).netloc.lower() not in {address.lower() for address in own}
