# New function (gateway team)

Add `check_header(secret, header) -> int` for HTTP headers. `header` is text (character codes) that should
read `Bearer ` (with one space) followed by the token text. Return -1 if the header doesn't start with
`Bearer `; otherwise return what `check_request` returns for the rest of the header. Keep it fast: it runs on
every request.
