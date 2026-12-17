#!/usr/bin/env bash
# Runs the repository checks from RULES.md that Checkstyle does not cover.
set -u
fail=0

# Check all tracked text files (excluding .bat files from tab/CRLF checks).
git grep -nIP '[^\x00-\x7F]' && { echo 'error: non-ASCII characters found'; fail=1; }
git grep -nIP '\t' -- . ':!*.bat' && { echo 'error: use spaces, not tabs'; fail=1; }
git grep -nIP '[ \t\r]+$' -- . ':!*.bat' && { echo 'error: remove trailing whitespace'; fail=1; }
while IFS= read -r -d '' f; do
    if [ -n "$(tail -c1 "$f")" ]; then echo "$f: error: missing trailing newline"; fail=1; fi
done < <(git grep -zlI -e '')

# Every mixin injector handler (including inactive Stonecutter branches) must start with wtd$.
git ls-files -z -- '*Mixin.java' | xargs -0 -r awk '
    FNR == 1 { p = 0; d = 0 }
    {
        s = $0; gsub(/"[^"]*"/, "", s)
        t = s; sub(/^[ \t]*(\/\*)?[ \t]*/, "", t)
        n = gsub(/\(/, "(", s) - gsub(/\)/, ")", s)
    }
    d > 0 { d += n; next }
    t ~ /^@(Inject|Redirect|ModifyArg|ModifyArgs|ModifyVariable|ModifyConstant|ModifyExpressionValue|ModifyReturnValue|WrapOperation|WrapWithCondition)\(/ { p = 1; d = n; next }
    p && t ~ /^@/ { d = n; next }
    p && (t ~ /^$/ || t ~ /^(\*\/)?\/\/\?/ || t ~ /^\*\/$/) { next }
    p {
        if (s !~ /wtd\$[A-Za-z0-9_]*[ \t]*\(/) { print FILENAME ":" FNR ": error: a handler name must start with wtd$"; bad = 1 }
        p = 0
    }
    END { exit bad }' || fail=1

exit $fail
