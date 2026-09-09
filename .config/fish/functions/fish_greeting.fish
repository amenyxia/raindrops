function fish_greeting
    clear
    if set -q KITTY_WINDOW_ID
        fastfetch
    else
        fastfetch -c ~/.config/fastfetch/config.nokitty.jsonc
    end
end
