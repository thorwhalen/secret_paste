"""The renderers fill every placeholder, refuse unsafe values, and the CLI's --check works."""

import re

import pytest

from secret_paste import Site, render_explainer, render_privatebin_template
from secret_paste.__main__ import main

SOLO = dict(
    operator="Ada",
    site="example.org",
    paste_url="https://secrets.apps.example.org/",
    explainer_url="https://apps.example.org/secrets/",
)


def test_explainer_has_no_placeholder_left_and_no_external_load():
    page = render_explainer(Site(**SOLO))
    assert "{{" not in page
    # self-contained: no script or stylesheet from anywhere
    assert not re.search(r"<script[^>]+src=", page)
    assert not re.search(r"<link[^>]+stylesheet", page)


def test_explainer_names_no_operator_but_the_site():
    """A site's explainer names its own operator only: nothing in the template may name
    this package's author or host (inoocq's copy is checked for exactly that)."""
    page = render_explainer(Site(**SOLO)).lower()
    assert "thorwhalen" not in page and "github.com/" not in page.replace(
        "github.com/privatebin", ""
    )


def test_explainer_points_at_the_paste_host():
    page = render_explainer(Site(**SOLO))
    assert page.count('href="https://secrets.apps.example.org/"') >= 3
    assert "Host: secrets.apps.example.org" in page
    assert "Secret paste · secrets.apps.example.org" in page
    assert "Me, the operator" in page


def test_a_paste_under_a_path_does_not_claim_its_own_origin():
    page = render_explainer(
        Site(**{**SOLO, "paste_url": "https://apps.example.org/paste/"})
    )
    assert "on its own address" not in page
    assert "Secret paste · apps.example.org/paste" in page
    assert "GET /paste/?" in page and "Host: apps.example.org" in page
    assert "on its own address (secrets.apps.example.org" in render_explainer(
        Site(**SOLO)
    )


def test_team_voice_and_brand():
    page = render_explainer(
        Site(**SOLO, voice="we", brand="acme", signin_phrase="an acme sign-in")
    )
    assert (
        "Us, the operators" in page
        and "We looked" in page
        and "Me, the operator" not in page
    )
    assert "acme · Secret paste" in page
    assert "Creating a paste needs an acme sign-in" in page


def test_caption_fits_its_note():
    """The note under "hunter2" is 144 units wide: its caption is two short lines (2026-11-30)."""
    page = render_explainer(Site(**SOLO))
    assert "the secret, in plain words" not in page
    assert ">the secret,</text>" in page and ">in plain words</text>" in page


def test_privatebin_template_links_the_explainer():
    php = render_privatebin_template(Site(**SOLO))
    assert 'href="https://apps.example.org/secrets/"' in php
    assert "require __DIR__ . '/bootstrap5.php';" in php
    # never on a page showing a paste: tapping it would navigate away from a burnt paste
    assert "($_SERVER['QUERY_STRING'] ?? '') === ''" in php
    assert "{{" not in php


@pytest.mark.parametrize(
    "field, value",
    [
        ("paste_url", "http://secrets.example.org/"),
        ("paste_url", "https://secrets.example.org"),
        ("explainer_url", "https://apps.example.org/secrets/' onclick='x"),
        ("explainer_url", "javascript:alert(1)"),
        ("explainer_url", "https://apps.example.org/secrets/\n"),
        ("paste_url", "https://../"),
        ("paste_url", "https://localhost/"),
    ],
)
def test_unsafe_urls_are_refused(field, value):
    with pytest.raises(ValueError):
        Site(**{**SOLO, field: value})


def test_unknown_site_key_is_refused():
    with pytest.raises(ValueError, match="unknown site keys"):
        Site.from_mapping({**SOLO, "operater": "typo"})


def test_cli_check(tmp_path):
    site = tmp_path / "site.toml"
    site.write_text("\n".join(f'{k} = "{v}"' for k, v in SOLO.items()))
    out = tmp_path / "index.html"
    assert main(["explainer", str(site), "-o", str(out), "--check"]) == 1
    assert main(["explainer", str(site), "-o", str(out)]) == 0
    assert main(["explainer", str(site), "-o", str(out), "--check"]) == 0
    out.write_text(out.read_text() + " ")
    assert main(["explainer", str(site), "-o", str(out), "--check"]) == 1
