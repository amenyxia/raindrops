function extract -d "extract common archive formats"
    if test (count $argv) -eq 0
        echo "usage: extract <archive>..." >&2
        return 1
    end

    for file in $argv
        if not test -f "$file"
            echo "extract: file not found: $file" >&2
            continue
        end

        switch $file
            case '*.tar.gz' '*.tgz'
                tar -xzf "$file"
            case '*.tar.xz' '*.txz'
                tar -xJf "$file"
            case '*.tar.bz2' '*.tbz2'
                tar -xjf "$file"
            case '*.tar.zst'
                if type -q zstd
                    tar --zstd -xf "$file"
                else
                    echo "extract: zstd not installed" >&2
                    return 1
                end
            case '*.tar'
                tar -xf "$file"
            case '*.zip'
                if type -q unzip
                    unzip "$file"
                else
                    echo "extract: unzip not installed" >&2
                    return 1
                end
            case '*.7z'
                if type -q 7z
                    7z x "$file"
                else
                    echo "extract: 7z not installed" >&2
                    return 1
                end
            case '*.rar'
                if type -q unrar
                    unrar x "$file"
                else
                    echo "extract: unrar not installed" >&2
                    return 1
                end
            case '*.gz'
                gunzip "$file"
            case '*.bz2'
                bunzip2 "$file"
            case '*.xz'
                unxz "$file"
            case '*.zst'
                if type -q unzstd
                    unzstd "$file"
                else
                    echo "extract: zstd not installed" >&2
                    return 1
                end
            case '*'
                echo "extract: unknown archive format: $file" >&2
                return 1
        end
    end
end
