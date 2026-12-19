__sai_suggest() {
  local out
  out="$(sai --print --quiet -- "$READLINE_LINE")" || return
  READLINE_LINE="$out"
  READLINE_POINT=${#READLINE_LINE}
}
bind -x '"\C-x\C-a": __sai_suggest'
