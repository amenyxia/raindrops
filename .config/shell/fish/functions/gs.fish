function gs --wraps='git status' -d "git status shorthand"
    git status $argv
end
