function unvenv -d "deactivate the active Python virtualenv"
    if functions -q deactivate
        deactivate
    else
        echo "unvenv: no active virtualenv" >&2
        return 1
    end
end
