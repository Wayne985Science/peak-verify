"""Conservative Crossref DOI checks. No network unless explicitly requested."""
import json
import re
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, build_opener
from urllib.error import HTTPError


def normalize(value):
    value = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value.strip(),
                   flags=re.I).lower()
    if not re.fullmatch(r"10\.[0-9]{4,9}/[-._;()/:a-z0-9]{1,240}", value):
        raise ValueError("not a supported DOI (conservative ASCII subset)")
    return value


class _DirectOnly(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def lookup(value, *, online=False, opener=None):
    doi = normalize(value)
    result = dict(doi=doi, status="syntax-only")
    if not online:
        return result
    url = "https://api.crossref.org/works/" + quote(doi, safe="")
    opener = opener or build_opener(_DirectOnly())
    try:
        with opener.open(url, timeout=10) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Crossref response too large")
        item = json.loads(raw)["message"]
        if normalize(item["DOI"]) != doi:
            raise ValueError("Crossref DOI mismatch")
        return dict(doi=doi, status="matched-crossref", title=(item.get("title") or [""])[0],
                    source=url)
    except HTTPError as ex:
        if ex.code == 404:
            return dict(doi=doi, status="not-found-in-crossref")
        raise
    except (KeyError, TypeError, AttributeError, IndexError) as ex:
        raise ValueError("malformed Crossref response") from ex
