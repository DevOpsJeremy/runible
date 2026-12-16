#!/usr/bin/env bash

for arg in ${@}; do
    if [[ "$arg" =~ ^-(h|-help)$ ]]; then
	echo "Usage: $0 [SNIPPETS_DIR] [SUB_DIR] [CMD_DOC_PAGE] CMD [CMD]...

  SNIPPETS_DIR  Path to snippets directory. Either the argument or the environment variable is required.
  SUB_DIR       Subdirectory under SNIPPETS_DIR in which to place the documents. Either the argument or the environment variable is required.
  CMD_DOC_PAGE  File relative to SUB_DIR which will hold all command documentation. Either the argument or the environment variable is required.
  CMD           Command(s) to document

Options:
  -h, --help  Show this message and exit.
"
 
	exit
    fi
done

if [[ -z "$SNIPPETS_DIR" ]]; then
	SNIPPETS_DIR="${1}"
	shift
fi

if [[ -z "$SNIPPETS_DIR" ]]; then
	echo "ERROR: Snippets directory required (e.g. docs/assets/includes)"
	exit 1
fi


if [[ -z "$SUB_DIR" ]]; then
	SUB_DIR="${1}"
	shift
fi

if [[ -z "$SUB_DIR" ]]; then
	echo "ERROR: Snippets subdirectory required (e.g. cmd)"
	exit 1
fi

if [[ -z "$CMD_DOC_PAGE" ]]; then
	CMD_DOC_PAGE="${1}"
	shift
fi

if [[ -z "$CMD_DOC_PAGE" ]]; then
	echo "ERROR: Command doc page required (e.g. command-line.md)"
	exit 1
fi

HEADING_LEVEL="${HEADING_LEVEL:-##}"

if [[ -z "$1" ]]; then
	echo "ERROR: No commands to document"
	exit 1
fi

set -euo pipefail

CMD_DOC_PATH=$SNIPPETS_DIR/$SUB_DIR/$CMD_DOC_PAGE
echo "--- Cmd doc: $CMD_DOC_PATH"

# Empty the command documentation page
echo '' > $CMD_DOC_PATH

while [ "$1" != "" ]; do
	PAGE="$(sed 's/ /_/g' <<<"$1").md"
	PAGE_RELATIVE=$SUB_DIR/$PAGE
	PAGE_PATH=$SNIPPETS_DIR/$PAGE_RELATIVE
	echo -e "\n --- $1 ---"
	echo -e "    Path: $PAGE_PATH\n"
	HEADING="${HEADING_LEVEL} $1"
	SNIPPET="\`\`\`text\n--8<-- \"${PAGE_RELATIVE}\"\n\`\`\`"

	echo -e "${HEADING}\n" | tee -a $CMD_DOC_PATH
	echo -e "${SNIPPET}\n" | tee -a $CMD_DOC_PATH

	$1 --help 2>&1 | tee $PAGE_PATH
	shift
done
