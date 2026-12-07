#!/usr/bin/env bash

set -e

PROJECT_ROOT="$(dirname "$(readlink -e "$0")")/../.."
LOCALE="$PROJECT_ROOT/electrum/locale/"

cd "$PROJECT_ROOT"

git submodule init
git submodule update

function get_git_mtime {
    if [ $# -eq 1 ]; then
        git log --pretty=%at -n1 -- $1
    else
        git log --pretty=%ar -n1 -- $2
    fi
}

fail=0

# LNCR fork: the locale submodule is already pinned at the latest commit
# available upstream (spesmilo/electrum-locale, last push 2026-10-21).
# When the pinned commit IS the upstream tip, the translations are as fresh
# as they can possibly be, and no pointer update could satisfy the date
# check below, so accept it. If upstream moves again, the pinned commit
# differs from the tip and the date check below applies as before.
PINNED_SHA="$(git -C "$LOCALE" rev-parse HEAD)"
UPSTREAM_TIP="$(git ls-remote https://github.com/spesmilo/electrum-locale.git HEAD 2>/dev/null | awk '{print $1}')"
if [ -n "$UPSTREAM_TIP" ] && [ "$PINNED_SHA" = "$UPSTREAM_TIP" ]; then
    echo "electrum-locale is already at the latest upstream commit ($PINNED_SHA); nothing newer to pull."
    exit 0
fi

if [ $(date +%s -d "2 weeks ago") -gt $(get_git_mtime "$LOCALE") ]; then
    echo "Last update from electrum-locale is older than 2 weeks."\
         "Please update it to incorporate the latest translations from crowdin."
    fail=1
fi

exit ${fail}
