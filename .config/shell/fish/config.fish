# Source CachyOS fish defaults if present, then re-source our fish_greeting so it wins.
if test -f /usr/share/cachyos-fish-config/cachyos-config.fish
    source /usr/share/cachyos-fish-config/cachyos-config.fish
    if test -f ~/.config/fish/functions/fish_greeting.fish
        source ~/.config/fish/functions/fish_greeting.fish
    end
end

for p in ~/.local/bin /usr/local/bin
    if test -d $p
        fish_add_path -g $p
    end
end

if status is-interactive
    # --- ABBREVIATIONS_START ---
    abbr -a ga  'git add'
    abbr -a gc  'git commit'
    abbr -a gd  'git diff'
    abbr -a gl  'git log --oneline -n 15'
    abbr -a gp  'git push'
    abbr -a gpl 'git pull'
    abbr -a ll  'ls -lah'
    abbr -a la  'ls -A'
    abbr -a ..  'cd ..'
    abbr -a ... 'cd ../..'
    # --- ABBREVIATIONS_END ---

    # --- STARSHIP_START ---
    if type -q starship
        starship init fish | source
    end
    # --- STARSHIP_END ---
end
