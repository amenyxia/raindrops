function extract -d "extract common archive types"
    if test -f "$argv"
        case "$argv"
            in *.tar.gz *.tgz) tar -xzf "$argv"
            in *.tar) tar -xf "$argv"
            in *.zip) if command -v unzip; unzip "$argv"; end
            in *.7z)  if command -v 7z; 7z x "$argv"; end
            in *) echo "unknown archive type: $argv"
        end
    end
end
