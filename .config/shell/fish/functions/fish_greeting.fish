function fish_greeting -d "show fastfetch greeting (kitty image, ascii pack, or auto)"
    clear
    if not type -q fastfetch
        return
    end

    set -l ff_dir ~/.config/fastfetch
    set -l kitty_cap 0
    if test "$TERM" = xterm-kitty; or set -q KITTY_WINDOW_ID; or set -q GHOSTTY_RESOURCES_DIR; or set -q WEZTERM_EXECUTABLE
        set kitty_cap 1
    end
    set -l is_ssh 0
    if set -q SSH_CONNECTION; or set -q SSH_TTY
        set is_ssh 1
    end

    set -l cfg "$ff_dir/config.nokitty.jsonc"
    set -l extra_args
    if test $kitty_cap -eq 1; and test -f "$ff_dir/config.jsonc"
        set cfg "$ff_dir/config.jsonc"
        # kitty-direct sends a local file path, which breaks over SSH; use inline kitty protocol instead
        if test $is_ssh -eq 1
            set extra_args --logo-type kitty
        end
    end

    # If a random logo pack directory is configured, pick one file at random
    if test -f "$ff_dir/.random-dir"
        set -l rdir (string trim <"$ff_dir/.random-dir")
        set -l candidates
        if test $kitty_cap -eq 1
            set candidates $rdir/*.png $rdir/*.jpg $rdir/*.webp $rdir/*.txt
        else
            set candidates $rdir/*.txt
        end
        if test (count $candidates) -gt 0
            set -l pick (random choice $candidates)
            if string match -q '*.txt' -- "$pick"
                fastfetch -c "$cfg" --logo-type file --logo "$pick"
            else if test $is_ssh -eq 1
                fastfetch -c "$cfg" --logo-type kitty --logo "$pick"
            else
                fastfetch -c "$cfg" --logo-type kitty-direct --logo "$pick"
            end
            return
        end
    end

    if test -f "$cfg"
        fastfetch -c "$cfg" $extra_args
    else
        fastfetch
    end
end
