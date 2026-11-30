<?php
/*
 * A PrivateBin template that is upstream's bootstrap5 template plus one link near the top:
 * "How this works", to the explainer page. Rendered by secret_paste; do not edit the copy
 * a platform installs, edit secret_paste/data/secretpaste.php and re-render.
 *
 * Install it read-only next to upstream's template (/srv/tpl/secretpaste.php in the
 * privatebin/nginx-fpm-alpine image) and set `template = "secretpaste"` in conf.php.
 * It includes upstream's file and inserts the link after the first anchor below, so an
 * image bump keeps upstream's page as it is. If upstream renames the anchor, the page
 * is served unchanged, without the link: check for id="secretpaste-howto" on the live page
 * after every image bump (the platforms' end-to-end scripts do). If upstream's file itself
 * is gone, `require` fails the page loudly rather than serving an empty one.
 *
 * The link is on the create page only (no query string), never on a page showing a paste:
 * a recipient of a burn-after-reading paste who tapped it before copying the secret would
 * navigate away from the only copy. A new tab is no way out, since PrivateBin's CSP sandbox
 * has no allow-popups. Upstream's footer link stays on every page, as before.
 *
 * Bootstrap classes only: PrivateBin's CSP allows no inline style or script.
 */
ob_start();
require __DIR__ . '/bootstrap5.php';
$secretPastePage = (string) ob_get_clean();
$secretPasteAnchor = '<section class="container-fluid mt-2">';
$secretPasteLink = '<p id="secretpaste-howto" class="alert alert-secondary py-2 mb-2">'
    . '<a class="alert-link" href="{{explainer_url}}">How this works, and what it cannot protect &rarr;</a>'
    . '</p>';
$secretPasteAt = ($_SERVER['QUERY_STRING'] ?? '') === ''
    ? strpos($secretPastePage, $secretPasteAnchor)
    : false;
echo $secretPasteAt === false
    ? $secretPastePage
    : substr_replace($secretPastePage, $secretPasteAnchor . $secretPasteLink, $secretPasteAt, strlen($secretPasteAnchor));
