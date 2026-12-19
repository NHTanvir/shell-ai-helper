function __sai_suggest
    set -l out (sai --print --quiet -- (commandline))
    and commandline -r -- $out
    commandline -f repaint
end
bind \cx\ca __sai_suggest
