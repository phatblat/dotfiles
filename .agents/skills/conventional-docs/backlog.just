set quiet

# Module recipes start in this file's directory; run from the repo root, where
# scripts/backlog.py reads docs/backlog/
set working-directory := '../..'

# Lists the slug of every open backlog item
[default]
list:
    python3 {{ justfile_directory() }}/scripts/backlog.py --root {{ quote(justfile_directory()) }} list

# Creates docs/backlog/<kebab-slug>.md from a title, with empty Problem and Outcome sections
new title:
    python3 {{ justfile_directory() }}/scripts/backlog.py --root {{ quote(justfile_directory()) }} new -- {{ quote(title) }}
