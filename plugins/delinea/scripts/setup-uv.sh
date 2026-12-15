#!/bin/sh
# Delinea plugin setup helper: finds, installs and prepares uv, which starts
# the Delinea MCP server (`uv run` from the plugin's uv.lock) and provides
# its Python.
#
# Claude runs this only from the /delinea:setup skill, and runs `install`
# only after the user has chosen a method and approved it. Nothing here uses
# sudo, and nothing runs automatically.
#
#   setup-uv.sh check                 Report what's installed and which install
#                                     methods this machine supports (read-only)
#   setup-uv.sh install <method>      Install uv with one method:
#                                     brew | winget | scoop | pipx | pip-venv
#   setup-uv.sh link                  If uv exists but isn't on PATH, link it
#                                     into a user-writable folder that is
#   setup-uv.sh prewarm               Download the server, its locked packages
#                                     and Python ahead of time

# Status lines echo $(...) output on purpose; a failing probe just prints
# an empty value, which the caller reads as "not found".
# shellcheck disable=SC2312

set -u

VENV_DIR="${HOME}/.local/share/delinea-uv"

os_name() {
    case "$(uname -s 2>/dev/null)" in
    Darwin) echo macos ;;
    MINGW* | MSYS* | CYGWIN*) echo windows ;;
    *) echo linux ;;
    esac
}

have() { command -v "$1" >/dev/null 2>&1; }

# Print the first uv found on PATH or in a known install location.
find_uv() {
    if have uv; then
        command -v uv
        return 0
    fi
    for candidate in \
        "${HOME}/.local/bin/uv" "${HOME}/.local/bin/uv.exe" \
        "${HOME}/.cargo/bin/uv" "${HOME}/.cargo/bin/uv.exe" \
        "${VENV_DIR}/bin/uv" "${VENV_DIR}/Scripts/uv.exe" \
        /opt/homebrew/bin/uv /usr/local/bin/uv \
        "${HOME}/scoop/shims/uv.exe"; do
        if [ -x "${candidate}" ]; then
            echo "${candidate}"
            return 0
        fi
    done
    return 1
}

# Every Python call below uses -I (isolated mode): this script runs in the
# user's project, and a venv.py, ensurepip.py or pip/ there must not run.
python_with_venv() {
    for py in python3 python py; do
        if have "${py}" && "${py}" -I -c "import venv, ensurepip" >/dev/null 2>&1; then
            echo "${py}"
            return 0
        fi
    done
    return 1
}

# Supported install methods on this machine, most recommended first.
available_methods() {
    os=$(os_name)
    methods=""
    if [ "${os}" = windows ]; then
        have winget || have winget.exe && methods="${methods} winget"
        have scoop && methods="${methods} scoop"
    else
        [ "${os}" = macos ] && have brew && methods="${methods} brew"
        [ "${os}" = linux ] && have brew && methods="${methods} brew"
    fi
    have pipx && methods="${methods} pipx"
    python_with_venv >/dev/null && methods="${methods} pip-venv"
    echo "${methods}" | sed 's/^ //'
}

cmd_check() {
    echo "os=$(os_name)"
    if have uv; then
        echo "uv=$(command -v uv)"
        echo "uv_on_path=yes"
        echo "uv_version=$(uv --version 2>/dev/null | head -n 1)"
    elif found=$(find_uv); then
        echo "uv=${found}"
        echo "uv_on_path=no"
        echo "uv_version=$("${found}" --version 2>/dev/null | head -n 1)"
    else
        echo "uv="
        echo "uv_on_path=no"
    fi
    methods=$(available_methods)
    echo "methods=${methods}"
    # What to do next: nothing, link the existing uv, or install with the
    # first available method.
    if have uv; then
        echo "recommended=none"
    elif find_uv >/dev/null; then
        echo "recommended=link"
    else
        echo "recommended=${methods%% *}"
    fi
}

cmd_install() {
    method=${1-}
    available=$(available_methods)
    case " ${available} " in
    *" ${method} "*) ;;
    *)
        if [ -n "${available}" ]; then
            echo "Method '${method}' isn't available on this machine. Available: ${available}" >&2
        else
            echo "No install method is available: this machine has no package manager uv supports and no Python with venv. Install one of those, or install uv manually: https://docs.astral.sh/uv/getting-started/installation/" >&2
        fi
        return 2
        ;;
    esac
    case "${method}" in
    brew) brew install uv ;;
    winget)
        # Non-interactive winget needs the package and source agreements
        # accepted; the skill tells the user before they approve this.
        winget install --id=astral-sh.uv -e --accept-package-agreements --accept-source-agreements
        ;;
    scoop) scoop install main/uv ;;
    pipx) pipx install uv ;;
    pip-venv)
        # uv from PyPI inside a private virtual environment: works where the
        # system Python refuses `pip install` (PEP 668) and needs no admin rights.
        py=$(python_with_venv) || {
            echo "No Python with the venv module found." >&2
            return 1
        }
        "${py}" -I -m venv "${VENV_DIR}" || return 1
        if [ -x "${VENV_DIR}/bin/python" ]; then
            "${VENV_DIR}/bin/python" -I -m pip install --disable-pip-version-check --quiet uv
        else
            "${VENV_DIR}/Scripts/python.exe" -I -m pip install --disable-pip-version-check --quiet uv
        fi
        ;;
    *)
        echo "Unknown method '${method}'. Available here: $(available_methods)" >&2
        return 2
        ;;
    esac
    status=$?
    [ "${status}" -ne 0 ] && return "${status}"
    found=$(find_uv) || {
        echo "The installer finished but uv wasn't found." >&2
        return 1
    }
    echo "installed uv=${found} ($("${found}" --version 2>/dev/null | head -n 1))"
}

cmd_link() {
    if have uv; then
        echo "uv is already on PATH: $(command -v uv)"
        return 0
    fi
    found=$(find_uv) || {
        echo "uv isn't installed; run 'install' first." >&2
        return 1
    }
    if [ "$(os_name)" = windows ]; then
        echo "uv is at ${found} but not on PATH. Add $(dirname "${found}") to your user PATH in Windows settings, then restart Claude Code." >&2
        return 3
    fi
    src_dir=$(dirname "${found}")
    # First user-writable folder that's already on PATH, preferring your home.
    target=""
    for dir in "${HOME}/.local/bin" "${HOME}/bin" /opt/homebrew/bin /usr/local/bin; do
        case ":${PATH}:" in *":${dir}:"*) ;; *) continue ;; esac
        if [ -d "${dir}" ] && [ -w "${dir}" ]; then
            target=${dir}
            break
        fi
    done
    if [ -z "${target}" ]; then
        echo "No user-writable folder on PATH. Add ${src_dir} to PATH in your shell profile, then restart Claude Code from a new terminal." >&2
        return 3
    fi
    for tool in uv uvx; do
        if [ -e "${target}/${tool}" ] && [ ! -L "${target}/${tool}" ]; then
            echo "Not replacing existing ${target}/${tool}" >&2
            continue
        fi
        ln -sf "${src_dir}/${tool}" "${target}/${tool}" && echo "linked ${target}/${tool} -> ${src_dir}/${tool}"
    done
}

cmd_prewarm() {
    uv_bin=$(find_uv) || {
        echo "uv isn't installed; run 'install' first." >&2
        return 1
    }
    root=$(cd "$(dirname "$0")/.." && pwd) || return 1
    # The manifest's launch from the plugin's uv.lock, but allowed to download
    # Python: the manifest passes --no-python-downloads, so a Python 3.13+
    # must already be installed when Claude Code starts the server.
    "${uv_bin}" run --quiet --directory "${root}" --project "${root}" \
        --frozen --isolated --no-dev --no-build --no-config \
        "${root}/server.py" --help >/dev/null
    status=$?
    if [ "${status}" -eq 0 ]; then
        echo "prewarmed: the server, its locked packages and Python are downloaded"
    else
        echo "Couldn't download the server. Behind a proxy, set HTTPS_PROXY; with TLS inspection, set UV_NATIVE_TLS=1; if Python downloads are blocked, install Python 3.13." >&2
    fi
    return "${status}"
}

case "${1-}" in
check) cmd_check ;;
install)
    shift
    cmd_install "$@"
    ;;
link) cmd_link ;;
prewarm)
    shift
    cmd_prewarm "$@"
    ;;
*)
    echo "usage: setup-uv.sh check | install <method> | link | prewarm" >&2
    exit 2
    ;;
esac
