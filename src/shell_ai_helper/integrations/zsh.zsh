__sai_suggest() {
  local out
  out="$(sai --print --quiet -- "$BUFFER")" || return
  BUFFER="$out"
  CURSOR=${#BUFFER}
  zle redisplay
}
zle -N __sai_suggest
bindkey '^X^A' __sai_suggest
