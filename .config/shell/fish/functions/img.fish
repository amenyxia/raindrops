function img --wraps='kitten clipboard -g image.png' -d "save clipboard image to a file (Kitty)"
    if not type -q kitten
        echo "img: requires Kitty's kitten binary" >&2
        return 1
    end
    set -l out image.png
    if test (count $argv) -ge 1
        set out $argv[1]
    end
    kitten clipboard -g "$out"
end
