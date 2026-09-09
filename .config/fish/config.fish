# Guard: only source the CachyOS fish config when present (not on Windows/Mac/Termux).
if test -f /usr/share/cachyos-fish-config/cachyos-config.fish
    source /usr/share/cachyos-fish-config/cachyos-config.fish
end

# fish_greeting now ships as a function file (functions/fish_greeting.fish)

if set -l index (contains -i ~/.no $fish_complete_path)
    set -e fish_complete_path[$index]
end

starship init fish | source
