function venv -d "activate a local Python virtualenv (.venv or venv)"
    set -l target $argv[1]
    if test -n "$target"
        if test -f "$target/bin/activate.fish"
            source "$target/bin/activate.fish"
            return $status
        end
        echo "venv: no activate.fish found in $target" >&2
        return 1
    end

    for dir in .venv venv
        if test -f "$dir/bin/activate.fish"
            source "$dir/bin/activate.fish"
            return $status
        end
    end

    echo "venv: no .venv or venv directory found here" >&2
    return 1
end
