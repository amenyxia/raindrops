function llmcpy -d "copy all text files under a directory to clipboard for LLMs"
    set -l root "."
    if test (count $argv) -ge 1
        set root $argv[1]
    end
    if not test -d "$root"
        echo "llmcpy: directory not found: $root" >&2
        return 1
    end

    # Pick the best available clipboard command for the current platform/terminal
    set -l clip_cmd
    if set -q KITTY_WINDOW_ID; and type -q kitten
        set clip_cmd kitten clipboard
    else if type -q wl-copy
        set clip_cmd wl-copy
    else if type -q pbcopy
        set clip_cmd pbcopy
    else if type -q xclip
        set clip_cmd xclip -selection clipboard
    else if type -q xsel
        set clip_cmd xsel --clipboard --input
    else if type -q termux-clipboard-set
        set clip_cmd termux-clipboard-set
    else if type -q clip.exe
        set clip_cmd clip.exe
    else
        echo "llmcpy: no clipboard utility found (tried kitten, wl-copy, pbcopy, xclip, xsel, termux-clipboard-set)" >&2
        return 1
    end

    set -l tmp (mktemp)
    set -l nfiles 0
    for f in (find "$root" \
        \( -name .git -o -name node_modules -o -name .venv -o -name venv -o -name __pycache__ -o -name dist -o -name build -o -name target \) -prune \
        -o -type f -print | sort)
        if type -q file
            if not file -b "$f" | string match -qi "*text*"
                continue
            end
        end
        printf "\n=== File: %s ===\n" "$f" >>"$tmp"
        cat "$f" >>"$tmp"
        set nfiles (math $nfiles + 1)
    end

    $clip_cmd <"$tmp"
    set -l bytes (wc -c <"$tmp" | string trim)
    rm -f "$tmp"
    echo "llmcpy: copied $nfiles text file(s) ($bytes bytes) via $clip_cmd[1]" >&2
end
