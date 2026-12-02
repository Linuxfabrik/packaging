# bash completion for the `wp` command
#
# Linuxfabrik: utils/wp-completion.bash of wp-cli/wp-cli v3.0.0, unchanged apart
# from this comment. Kept as upstream wrote it, so it can be compared with later
# releases; the word splitting shellcheck reports is intended, IFS is a newline.
# shellcheck disable=SC2086,SC2155,SC2206,SC2207

_wp_complete() {
	local OLD_IFS="$IFS"
	local cur=${COMP_WORDS[COMP_CWORD]}

	IFS=$'\n';  # want to preserve spaces at the end
	local opts="$(wp cli completions --line="$COMP_LINE" --point="$COMP_POINT")"

	if [[ "$opts" =~ \<file\>\s* ]]
	then
		COMPREPLY=( $(compgen -f -- $cur) )
	elif [[ $opts = "" ]]
	then
		COMPREPLY=( $(compgen -f -- $cur) )
	else
		COMPREPLY=( ${opts[*]} )
	fi

	IFS="$OLD_IFS"
	return 0
}
complete -o nospace -F _wp_complete wp
