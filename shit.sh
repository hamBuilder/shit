#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

fix_cmd() {
    local exit_code=$?
    local last_cmd=$(fc -ln -2 -2 | sed 's/^[[:space:]]*//')

    if [[ "$last_cmd" == "${FUNCNAME[0]}" ]]; then
        last_cmd=$(fc -ln -3 -3 | sed 's/^[[:space:]]*//')
    fi

    local cmd_stderr=""
    if [[ -n "$last_cmd" ]]; then
        cmd_stderr=$(timeout 3s bash -c "$last_cmd" 2>&1 >/dev/null)
    fi

    # Read all candidate suggestions into a Bash array
    local -a suggestions
    mapfile -t suggestions < <(python3 "$SCRIPT_DIR/core.py" "$exit_code" "$last_cmd" "$cmd_stderr")

    local count=${#suggestions[@]}
    if (( count == 0 )); then
        echo "No fix found for: $last_cmd"
        return 1
    fi

    local idx=0
    while true; do
        # Clear current line (\r\033[K) and show current suggestion + index
        if (( count > 1 )); then
            printf "\r\033[KRun [%d/%d]: \033[1;32m%s\033[0m [Enter=run, ↑/↓ or n=next, q=quit] " \
                $((idx + 1)) "$count" "${suggestions[$idx]}"
        else
            printf "\r\033[KRun: \033[1;32m%s\033[0m [Enter/y=run, q=quit] " "${suggestions[$idx]}"
        fi

        # Read 1 character silently
        IFS= read -rsn1 key

        # Detect ANSI escape sequences for Up/Down arrow keys
        if [[ "$key" == $'\x1b' ]]; then
            read -rsn2 -t 0.1 rest
            key+="$rest"
        fi

        case "$key" in
            ""|"y"|"Y") # Enter or y -> Execute
                echo ""
                local chosen="${suggestions[$idx]}"
                history -s "$chosen"
                eval "$chosen"
                return $?
                ;;
            $'\x1b[B'|"n"|"N"|$'\t') # Down arrow, n, or Tab -> Next
                idx=$(( (idx + 1) % count ))
                ;;
            $'\x1b[A'|"p"|"P") # Up arrow or p -> Previous
                idx=$(( (idx - 1 + count) % count ))
                ;;
            "q"|"Q"|$'\x1b') # q or Esc -> Cancel
                echo ""
                return 0
                ;;
        esac
    done
}
