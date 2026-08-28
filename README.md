# Publish to updates.page

Publish a changelog entry to [updates.page](https://updates.page) from the
workflow that already cuts your release.

```yaml
- uses: updates-page/publish-changelog@v1
  with:
    token: ${{ secrets.UPDATESPAGE_TOKEN }}
    title: ${{ github.event.release.name || github.event.release.tag_name }}
    content-file: notes.html
```

## Quick start

Add `UPDATESPAGE_TOKEN` to your repository secrets, then:

```yaml
name: Changelog
on:
  release:
    types: [published]

jobs:
  changelog:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      # Release bodies are Markdown; the changelog takes HTML. Convert — do not
      # wrap. See "The body is HTML, not Markdown" below.
      - name: Render release notes to HTML
        env:
          BODY: ${{ github.event.release.body }}
        run: npx --yes marked@18.0.11 --gfm -o notes.html <<< "$BODY"

      - uses: updates-page/publish-changelog@v1
        id: changelog
        with:
          token: ${{ secrets.UPDATESPAGE_TOKEN }}
          title: ${{ github.event.release.name || github.event.release.tag_name }}
          content-file: notes.html
          summary: Released ${{ github.event.release.tag_name }}

      - run: echo "Published ${{ steps.changelog.outputs.url }}"
```

## Getting a token

```bash
npm install -g @updatespage/cli
updates login --device
```

Then create a machine key from **Settings → API keys** in the dashboard and put
it in the repository secret. A machine key is restricted to posts, categories,
uploads and imports, which is what this Action needs and nothing more — the
right shape for a credential living in CI.

API access is included for the first 14 days of a new account and continues on
the Pro plan.

## Inputs

| Input | Default | |
|---|---|---|
| `token` | — | **Required.** Always from a secret. |
| `title` | — | Post title. Required unless `post-id` is set. |
| `content` | — | Body, as an **HTML fragment**. See below. |
| `content-file` | — | Path to a file holding the HTML body. Wins over `content`. |
| `summary` | — | One sentence, shown in the feed and the embed. |
| `category-id` | — | Category to file under. Omit for the account default. |
| `url` | — | Point the entry at an external page. |
| `cover-image` | — | Path to a local png/jpg/gif/webp. |
| `post-id` | — | Act on an existing post instead of creating one. With `draft: false` it publishes that post; with `draft: true` it updates it in place and leaves it a draft. |
| `draft` | `false` | Create without publishing. |
| `private` | `false` | Publish without listing publicly. |
| `at` | — | Schedule for an ISO 8601 instant. Include a `Z` or offset. |
| `cli-version` | `1.4.1` | Version of `@updatespage/cli` to install. |

## Outputs

| Output | |
|---|---|
| `id` | The post id. |
| `url` | The post's public URL, when it has one. |
| `status` | `draft`, `scheduled` or `published`. |

## Three things worth knowing

### The body is HTML, not Markdown

Markdown does not fail — it publishes literally, so your changelog shows
`**Dark mode**` as raw characters on a live public page. GitHub release bodies
are Markdown, so converting them is a real step, not a formality.

For anything longer than a sentence use `content-file`, which avoids YAML block
scalars and shell quoting entirely:

```yaml
- run: node scripts/notes-to-html.js > notes.html
- uses: updates-page/publish-changelog@v1
  with:
    token: ${{ secrets.UPDATESPAGE_TOKEN }}
    title: ${{ github.event.release.name || github.event.release.tag_name }}
    content-file: notes.html
```

### This publishes by default, and that is deliberate

The skill for coding agents defaults to a draft, because an agent inferring
intent from a diff should not reach your customers unreviewed. An Action is the
opposite case: a human tagged a release and pushed it. That *is* the
confirmation, and a release workflow that stops at a draft somebody must go and
click is a release workflow nobody keeps.

Set `draft: true` if you want the entry staged for review, and pair it with the
`id` output:

```yaml
- uses: updates-page/publish-changelog@v1
  id: draft
  with:
    token: ${{ secrets.UPDATESPAGE_TOKEN }}
    title: ${{ github.event.release.name || github.event.release.tag_name }}
    content-file: notes.html
    draft: true
- run: echo "Review it, then run — updates publish ${{ steps.draft.outputs.id }}"
```

### Inputs are never interpolated into the shell

Every input reaches the script as an environment variable and is passed to the
CLI as a distinct argument. A release body containing backticks, `$(...)` or a
stray quote is inert.

This matters because release notes and tag messages are frequently written by
people who are not you — a `${{ }}` interpolated straight into a `run:` block
splices the value into the script source. If you fork this Action, keep the
`env:` indirection.

## Versioning

Pin to the major tag:

```yaml
- uses: updates-page/publish-changelog@v1
```

`cli-version` pins the CLI the Action installs, so a CLI release cannot change
your workflow's behaviour without you choosing it.

## Links

- [updates.page](https://updates.page) · [Documentation](https://docs.updates.page)
- [Agent tooling](https://github.com/updates-page/agent-tooling) — the skill and plugins
- [CLI](https://github.com/updates-page/cli)

## Contributing

```bash
pip install pyyaml
python3 script/check-docs.py
```

Parses every YAML block in this README as well as `examples/`, since three of
this repo's first review findings were the example file being right and the
README being wrong about the same workflow — and a fourth was a README block
that was not valid YAML at all. It also pins down the things about `action.yml`
that fail silently: no GitHub expression inside a `run:` block, and every
env-mapped input declared.

CI runs it, and separately invokes the action against itself with no token: it
must fail *from the script*, having loaded and started.

## Licence

MIT.
