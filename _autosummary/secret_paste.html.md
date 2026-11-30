# secret_paste

The pages around a self-hosted, zero-knowledge secret paste (PrivateBin), from one source.

A site that runs PrivateBin for its people needs two things that PrivateBin does not ship:
an explainer (how the key stays in the link’s `#fragment`, what the server can and cannot
see, an honest threat model, a live in-page demo) and a way to reach it from the paste
page itself. This package holds both as templates, so a fix to either lands once and
every site that renders them gets it.

```pycon
>>> site = Site(operator="Ada", site="example.org",
...             paste_url="https://secrets.apps.example.org/",
...             explainer_url="https://apps.example.org/secrets/")
>>> html = render_explainer(site)
>>> 'href="https://secrets.apps.example.org/"' in html and '{{' not in html
True
>>> 'href="https://apps.example.org/secrets/"' in render_privatebin_template(site)
True
```

From the shell (`python -m secret_paste` or `secret-paste`), with a TOML file holding
the same fields:

```default
secret-paste explainer site.toml -o frontend/index.html
secret-paste privatebin-template site.toml -o server/secretpaste.php
secret-paste explainer site.toml -o frontend/index.html --check   # exit 1 if stale
```

### Functions

| [`render_explainer`](#secret_paste.render_explainer)(site)           | The explainer page: one self-contained HTML file, no external loads.                                                           |
|-----------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------|
| [`render_privatebin_template`](#secret_paste.render_privatebin_template)(site) | A PrivateBin template: upstream's bootstrap5 page plus a "How this works" link near the top, pointing at `site.explainer_url`. |

### Classes

| [`Site`](#secret_paste.Site)(operator, site, paste_url, explainer_url)   | What differs between two sites that run the same secret paste.   |
|---------------------------------------------------------------------------------------------------|------------------------------------------------------------------|

### *class* secret_paste.Site(operator, site, paste_url, explainer_url, voice='I', signin_phrase='a sign-in', brand='', og_image='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What differs between two sites that run the same secret paste.

`paste_url` is where PrivateBin answers (ideally its own host, so its page shares
no origin with anything else); `explainer_url` is where the explainer is served.
`voice` is `"I"` for a site run by one person, `"we"` for a team.

#### *classmethod* from_mapping(data)

A `Site` from a mapping (a parsed TOML file), refusing unknown keys.

* **Return type:**
  [`Site`](#secret_paste.Site)

### secret_paste.render_explainer(site)

The explainer page: one self-contained HTML file, no external loads.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### secret_paste.render_privatebin_template(site)

A PrivateBin template: upstream’s bootstrap5 page plus a “How this works” link
near the top, pointing at `site.explainer_url`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
