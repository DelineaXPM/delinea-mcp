#!/bin/sh
# Point the Claude Code plugin at a delinea-mcp version already on PyPI:
# the plugin version, its pyproject pin, every quoted pin in the plugin and
# docs, and plugins/delinea/uv.lock.
#
#   scripts/bump-plugin-pin.sh 3.2.0
#
# Run from the repository root. publish-pypi.yml runs it after each stable
# release; it also works by hand. Needs jq and uv.
set -eu

new=${1:?usage: scripts/bump-plugin-pin.sh <version>}
# plugin.json's version always equals the pinned delinea-mcp version.
old=$(jq -r .version plugins/delinea/.claude-plugin/plugin.json)
# Escape dots so sed matches 3.1.0 literally, not 3x1y0.
old_re=$(printf '%s' "${old}" | sed 's/\./\\./g')
[ "${old}" != "${new}" ] || {
    echo "plugin already pins ${new}"
    exit 0
}
# Never move backwards: a manual run from an older tag, or an older release's
# job finishing late, would otherwise downgrade main. PEP 440 order (rc < final).
if uv run --quiet --no-project --with packaging python -c \
    'import sys; from packaging.version import Version as V; sys.exit(V(sys.argv[1]) > V(sys.argv[2]))' \
    "${new}" "${old}"; then
    echo "plugin already pins ${old}, newer than ${new}; nothing to do"
    exit 0
fi

# jq can't edit in place: write a temp file, then replace.
jq --arg v "${new}" '.version = $v' plugins/delinea/.claude-plugin/plugin.json >plugin.json.tmp
mv plugin.json.tmp plugins/delinea/.claude-plugin/plugin.json
# The plugin project's own version; the dependency pin is caught below.
# -i.bak works on both GNU and BSD sed; each backup is removed right after.
sed -i.bak "s/^version = \"${old_re}\"\$/version = \"${new}\"/" plugins/delinea/pyproject.toml
rm -f plugins/delinea/pyproject.toml.bak
# Every quoted pin: pyproject dependency, README, skills, docs.
grep -rlF "delinea-mcp==${old}" plugins/delinea docs | while read -r file; do
    sed -i.bak "s/delinea-mcp==${old_re}/delinea-mcp==${new}/g" "${file}"
    rm -f "${file}.bak"
done
# Fails until PyPI serves the version (publish-pypi.yml retries).
# --no-config: ignore uv.toml / [tool.uv] that could swap the index.
# --upgrade-package: move delinea-mcp; others change only if it needs them to.
uv lock --no-config --directory plugins/delinea --upgrade-package delinea-mcp
echo "plugin bumped ${old} -> ${new}"
