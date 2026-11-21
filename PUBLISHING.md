---
title: Publishing Diggy Digs Data with Quarto
draft: true
execute:
  enabled: false
---

# Publishing Diggy Digs Data with Quarto

The source website is this repository. `_quarto.yml` defines its website configuration. The [Quarto Publish workflow](.github/workflows/build-website.yaml) runs when changes reach `main` or when manually dispatched in GitHub Actions. It sets up the environment and Quarto, then targets `gh-pages`. Treat a push to `main` and a manual dispatch as publish actions.

## Prepare and preview

1. Start from the repository root and review the working tree. Use the existing `environment.yml` for articles that run Python. Check your local Quarto installation with `quarto --version`.
2. For a new post, create `posts/<slug>/index.qmd` and keep `draft: true` while reviewing. Use `quarto preview` to inspect the page. Set title, description, categories and the intended date before publication.
3. For a data-dependent post, verify a named warehouse release, then prepare its approved download snapshot and charts. Record the release and relevant provenance in the post. Check any downloadable file and hosted report separately.
4. Run `quarto render` locally and inspect the rendered site. Confirm the article listing, title, images, code blocks and links. Review changed computational outputs. `posts/_metadata.yml` sets `freeze: true`, so a full site render can reuse earlier computational output. Render the relevant article explicitly when regenerating its computations, and check the resulting frozen files before publishing. Static methods drafts have execution disabled and their displayed code examples are written as ordinary fences.

## Publish and verify

1. Review and authorise the exact source changes and required frozen outputs. Set the completed post's production metadata and remove `draft: true` after review.
2. Publish through the approved branch changes to `main`, or dispatch the workflow for the approved revision. Watch the run for render or deployment errors.
3. Open the live article and listing after deployment. Check charts, downloads and any embedded report against the approved version. Record the site commit/workflow run and warehouse release if the page uses data.

## Roll back a site change

Restore the previous approved site source revision or revert the relevant change, including matching assets and frozen results. Run the same publication workflow and verify the live pages again. A site rollback is separate from switching a warehouse release or refreshing a hosted Power BI report.
