# Tickets for this session (do them in order)

## Ticket 1

Empty files are allowed now. In `accept_uploads`, a file of size 0 is accepted when it fits (the bytes accepted so far plus 0 are at most `quota`) and uses no quota; sizes below 0 are still rejected. Example: accept_uploads([5, 0, 7, 3, -2], 9) = [1, 1, 0, 1, 0].

## Ticket 2

Paths from the web uploader can carry a query string. In `normalize_path`, drop everything from the first `?` (code 63) on, then normalize what is left; e.g. normalize_path("/a/./b?x=/../y") = "/a/b". Also, the CDN team reports that `normalize_path` fails on paths with spaces or accented letters (for example `/my docs/résumé.pdf`); they need it to accept those paths and normalize them like any other.

## Ticket 3

Share tokens are now case-insensitive: `link_ok` treats the letters A-Z in the token and in the key as the matching a-z (the `/s/` prefix itself stays lowercase). Example: link_ok("AbC9", "/s/aBc9/x") = true. Also, some users paste links with tokens tens of thousands of characters long and every check takes a while; once the first character that differs is found there is no need to look at the rest, so stop there.
