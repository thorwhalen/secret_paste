"""The pages around a self-hosted, zero-knowledge secret paste (PrivateBin), from one source.

A site that runs PrivateBin for its people needs two things that PrivateBin does not ship:
an explainer (how the key stays in the link's ``#fragment``, what the server can and cannot
see, an honest threat model, a live in-page demo) and a way to reach it from the paste
page itself. This package holds both as templates, so a fix to either lands once and
every site that renders them gets it.

>>> site = Site(operator="Ada", site="example.org",
...             paste_url="https://secrets.apps.example.org/",
...             explainer_url="https://apps.example.org/secrets/")
>>> html = render_explainer(site)
>>> 'href="https://secrets.apps.example.org/"' in html and '{{' not in html
True
>>> 'href="https://apps.example.org/secrets/"' in render_privatebin_template(site)
True

From the shell (``python -m secret_paste`` or ``secret-paste``), with a TOML file holding
the same fields::

    secret-paste explainer site.toml -o frontend/index.html
    secret-paste privatebin-template site.toml -o server/secretpaste.php
    secret-paste explainer site.toml -o frontend/index.html --check   # exit 1 if stale
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, fields
from importlib.resources import files
from typing import Literal
from urllib.parse import urlsplit

__all__ = [
    "RENDERERS",
    "Site",
    "render_explainer",
    "render_privatebin_template",
]

_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
# A URL we write into HTML attributes and a PHP single-quoted string: https, a host,
# an optional plain path. Nothing that needs escaping in either place.
_SAFE_URL = re.compile(
    r"https://[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+"
    r"(?::[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?"
)


@dataclass(frozen=True)
class Site:
    """What differs between two sites that run the same secret paste.

    ``paste_url`` is where PrivateBin answers (ideally its own host, so its page shares
    no origin with anything else); ``explainer_url`` is where the explainer is served.
    ``voice`` is ``"I"`` for a site run by one person, ``"we"`` for a team.
    """

    operator: str
    site: str
    paste_url: str
    explainer_url: str
    voice: Literal["I", "we"] = "I"
    signin_phrase: str = "a sign-in"
    brand: str = ""
    og_image: str = ""

    def __post_init__(self):
        for name in ("paste_url", "explainer_url") + (
            ("og_image",) if self.og_image else ()
        ):
            value = getattr(self, name)
            if not _SAFE_URL.fullmatch(value):
                raise ValueError(f"{name} must be a plain https URL, got {value!r}")
        if not self.paste_url.endswith("/"):
            raise ValueError(f"paste_url must end with '/', got {self.paste_url!r}")
        if self.voice not in ("I", "we"):
            raise ValueError(f"voice must be 'I' or 'we', got {self.voice!r}")

    @classmethod
    def from_mapping(cls, data: Mapping) -> Site:
        """A ``Site`` from a mapping (a parsed TOML file), refusing unknown keys."""
        known = {f.name for f in fields(cls)}
        if unknown := set(data) - known:
            raise ValueError(
                f"unknown site keys {sorted(unknown)}; known: {sorted(known)}"
            )
        return cls(**data)


def _template(name: str) -> str:
    return files(__package__).joinpath("data", name).read_text(encoding="utf-8")


def _fill(template: str, values: Mapping[str, str]) -> str:
    """Replace every ``{{name}}``; a placeholder without a value, or a value without a
    placeholder, is an error (a template and its renderer that drifted apart)."""
    used = set(_PLACEHOLDER.findall(template))
    if missing := used - set(values):
        raise KeyError(f"template placeholders without a value: {sorted(missing)}")
    if extra := set(values) - used:
        raise KeyError(f"values without a placeholder in the template: {sorted(extra)}")
    return _PLACEHOLDER.sub(lambda m: values[m.group(1)], template)


def _explainer_values(site: Site) -> dict[str, str]:
    e = html.escape
    parts = urlsplit(site.paste_url)
    host = parts.hostname or ""
    path = parts.path or "/"
    own_host = path == "/"
    kicker = " · ".join(
        p
        for p in (
            site.brand,
            "Secret paste",
            host + ("" if own_host else path.rstrip("/")),
        )
        if p
    )
    # Say "its own address" only when it is one: a paste under a path shares its origin.
    address_clause = (
        f"on its own address ({e(host)}, so it shares no origin with the other tools on {e(site.site)}), "
        if own_host
        else ""
    )
    if site.og_image:
        social = (
            f'<meta property="og:image" content="{e(site.og_image)}">\n'
            '<meta property="og:image:width" content="1200">\n'
            '<meta property="og:image:height" content="630">\n'
            '<meta name="twitter:card" content="summary_large_image">'
        )
    else:
        social = '<meta name="twitter:card" content="summary">'
    solo = site.voice == "I"
    return {
        "social_card_html": social,
        "kicker": e(kicker),
        "paste_url": e(site.paste_url),
        # A JS string literal inside an inline <script>: json, and no "</" can close it.
        "paste_url_js": json.dumps(site.paste_url).replace("</", "<\\/"),
        "paste_path": e(path),
        "address_clause": address_clause,
        "paste_host": e(host),
        "operator_title": "Me, the operator, being curious"
        if solo
        else "Us, the operators, being curious",
        "operator_can_see": (
            "I can see that a paste exists and how big it is. I can't read it."
            if solo
            else "We can see that a paste exists and how big it is. We can't read it."
        ),
        "we_looked": "I looked" if solo else "We looked",
        "signin_phrase": e(site.signin_phrase),
        "operator": e(site.operator),
        "site": e(site.site),
    }


def render_explainer(site: Site) -> str:
    """The explainer page: one self-contained HTML file, no external loads."""
    return _fill(_template("explainer.html"), _explainer_values(site))


def render_privatebin_template(site: Site) -> str:
    """A PrivateBin template: upstream's bootstrap5 page plus a "How this works" link
    near the top, pointing at ``site.explainer_url``."""
    return _fill(_template("secretpaste.php"), {"explainer_url": site.explainer_url})


RENDERERS = {
    "explainer": render_explainer,
    "privatebin-template": render_privatebin_template,
}
