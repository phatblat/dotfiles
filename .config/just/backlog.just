set quiet

# Module recipes start in this file's directory; run from the repo root, where
# scripts/backlog.py reads docs/backlog/
set working-directory := '../..'

# Lists open backlog items grouped by priority (Urgent first); a priority argument prints only that group
[default]
list priority="":
    python3 {{ justfile_directory() }}/scripts/backlog.py --root {{ quote(justfile_directory()) }} list {{ if priority != "" { quote(priority) } else { "" } }}

# Creates docs/backlog/<kebab-slug>.md from a title, with Priority: and optional Size: (S, M or L)
new title priority="Unprioritized" size="":
    python3 {{ justfile_directory() }}/scripts/backlog.py --root {{ quote(justfile_directory()) }} new -- {{ quote(title) }} {{ quote(priority) }} {{ if size != "" { quote(size) } else { "" } }}

# Prints "<slug> <Size> <points>" for the first ready item, by priority then slug, that fits a budget of points, or "none"; trailing slugs are passed over
[positional-arguments]
next points *skip:
    python3 {{ justfile_directory() }}/scripts/backlog.py --root {{ quote(justfile_directory()) }} next -- "$@"
