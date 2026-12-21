# Refactor (platform team)

No behavior change; callers keep importing every public function from the main `solution` file.
Move the hex parsing (`parse_hex` and its helpers) into a new file `hex.yor`. `solution.yor` must still export
`parse_hex`.
