#!/bin/sh
set -eu
umask 077

if ! printf '%s\n' "${GH_REPO:-}" | grep -Eq '^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+$'; then
    echo 'Set AEON_GITHUB_REPO to the GitHub fork in owner/repo format.' >&2
    exit 1
fi

if [ ! -r /run/secrets/github_token ]; then
    echo 'The github_token secret must be readable by the dashboard container (UID 1000).' >&2
    exit 1
fi
GH_TOKEN="$(tr -d '\r\n' </run/secrets/github_token)"
case "$GH_TOKEN" in
    ''|*[!A-Za-z0-9_]*)
        echo 'The github_token secret must contain a GitHub token.' >&2
        exit 1
        ;;
esac
export GH_TOKEN GH_PROMPT_DISABLED=1 GIT_TERMINAL_PROMPT=0

# Configure an in-memory Git helper only for GitHub HTTPS. Keep both the
# checkout's origin and its Git config free of credentials.
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0=credential.https://github.com.helper
export GIT_CONFIG_VALUE_0='!gh auth git-credential'
export PATH="$HOME/.local/bin:$PATH"

origin="https://github.com/$GH_REPO.git"
if [ ! -e "$AEON_REPO_ROOT" ]; then
    staging="$(mktemp -d "${AEON_REPO_ROOT%/*}/.clone.XXXXXXXX")"
    trap 'rm -rf -- "$staging"' EXIT
    trap 'exit 1' HUP INT TERM
    git clone --branch main --single-branch -- "$origin" "$staging/repo"
    git -C "$staging/repo" config user.name "${AEON_GIT_NAME:-Aeon Dashboard}"
    git -C "$staging/repo" config user.email "${AEON_GIT_EMAIL:-aeon-dashboard@users.noreply.github.com}"
    mv -T -- "$staging/repo" "$AEON_REPO_ROOT"
    rmdir "$staging"
    trap - EXIT HUP INT TERM
fi

if [ "$(git -C "$AEON_REPO_ROOT" remote get-url origin)" != "$origin" ]; then
    echo 'The persistent checkout belongs to another GitHub repository. Use a separate volume for the new fork.' >&2
    exit 1
fi

exec node server.js
