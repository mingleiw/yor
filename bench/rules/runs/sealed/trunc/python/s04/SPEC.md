# Shared file links

A file-sharing service. Text (paths, links, keys) is a list of character codes. Three functions:

**normalize_path(path)**: the canonical form of an upload path. `path` is split at every `/` (47). Empty parts
and `.` parts are dropped; a `..` part removes the part kept just before it (at the top it is dropped, it never
goes above the top). The result is `/` followed by the kept parts joined with `/`, or just `/` when no part is
kept (a path that doesn't start with `/` is read as if it did). A valid call has a non-empty `path` that holds
only printable ASCII characters other than space (codes 33..126).

**link_ok(key, link)**: share links look like `/s/<token>` or `/s/<token>/<anything>`. Returns true if `link`
starts with `/s/` and the token (the text after `/s/` up to the next `/`, or to the end) is exactly `key`: same
length, same character at every position. Otherwise false. A valid call has a non-empty `key` made only of
ASCII letters and digits (`0-9`, `A-Z`, `a-z`); `link` may hold anything (any length, any 64-bit integers).

**accept_uploads(sizes, quota)**: `sizes[i]` is the size in bytes of the i-th file of an upload batch, in order.
Going through the files in order, a file is accepted if its size is at least 1 and the bytes accepted so far
plus its size are at most `quota`; otherwise it is rejected and the next file is considered. Returns a list of
the same length: 1 for an accepted file, 0 for a rejected one. `sizes` and `quota` may be any 64-bit integers
(with a negative quota nothing is accepted).

Examples: normalize_path("/a//b/./c/../d/") = "/a/b/d", normalize_path("/../x/..") = "/", normalize_path("a/b") = "/a/b";
link_ok("k3Y", "/s/k3Y/report.pdf") = true, link_ok("k3Y", "/s/k3y") = false, link_ok("k3Y", "/s/k3Yz") = false;
accept_uploads([5, 0, 7, 3, -2], 9) = [1, 0, 0, 1, 0].
