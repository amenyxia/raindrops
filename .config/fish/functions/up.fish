function up -d "move up N parent directories (default 1)"
    set -l levels 1
    if test (count $argv) -ge 1
        if string match -qr '^[0-9]+$' -- $argv[1]
            set levels $argv[1]
        else
            echo "usage: up [levels]" >&2
            return 1
        end
    end

    set -l target ""
    for i in (seq 1 $levels)
        set target "$target../"
    end
    if test -n "$target"
        cd $target
    end
end
