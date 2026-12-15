#!/usr/bin/env bash

if [[ "$1" =~ -(h|-help) ]]; then
	echo "help"
	exit
fi

SNIPPETS_DIR="${1:-$SNIPPETS_DIR}"
SUB_DIR="${2:-$SUB_DIR}"
CMD_DOC_PAGE="${3:-$CMD_DOC_PAGE}"
HEADING_LEVEL="${HEADING_LEVEL:-##}"

if [[ -z "$SNIPPETS_DIR" ]]; then
	echo "ERROR: Snippets directory required (e.g. docs/assets/includes)"
	exit 1
fi

if [[ -z "$CMD_DOC_PAGE" ]]; then
	echo "ERROR: Command doc page required (e.g. command-line.md)"
	exit 1
fi

if [[ -z "$4" ]]; then
	echo "ERROR: No commands to document"
	exit 1
fi

set -e

CMD_DOC_PATH=$SNIPPETS_DIR/$SUB_DIR/$CMD_DOC_PAGE
echo "--- Cmd doc: $CMD_DOC_PATH"

# Empty the command documentation page
echo '' > $CMD_DOC_PATH

while [ "$4" != "" ]; do
	PAGE="$(sed 's/ /_/g' <<<"$4").md"
	PAGE_RELATIVE=$SUB_DIR/$PAGE
	PAGE_PATH=$SNIPPETS_DIR/$PAGE_RELATIVE
	echo -e "\n --- $4 ---"
	echo -e "    Path: $PAGE_PATH\n"
	HEADING="${HEADING_LEVEL} $4"
	SNIPPET="\`\`\`text\n--8<-- \"${PAGE_RELATIVE}\"\n\`\`\`"

	echo -e "${HEADING}\n" | tee -a $CMD_DOC_PATH
	echo -e "${SNIPPET}\n" | tee -a $CMD_DOC_PATH

	$4 --help 2>&1 | tee $PAGE_PATH
	shift
done
