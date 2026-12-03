# Diggy Digs Data

My data science portfolio and blog. I write about football data, healthcare analytics, and the work that goes into turning messy source data into something people can explore. The site includes articles, interactive dashboards, and downloadable datasets.

[Browse the site](https://diggydigsdata.github.io/) · [About me](https://diggydigsdata.github.io/about.html)

## Selected projects

- [Building a football data platform](https://diggydigsdata.github.io/posts/football-data-platform/) documents how I collect, verify, and organise football data for analysis.
- [Penalties across time and space](https://diggydigsdata.github.io/posts/penalties-across-time-and-space/) examines penalty frequency since VAR, tournament shootouts, and differences across Europe’s Big Five leagues.
- [Northern Ireland waiting lists](https://diggydigsdata.github.io/posts/waiting-lists-dashboard/) combines Python data preparation with an interactive Power BI report on hospital waiting times. The [companion dataset](https://diggydigsdata.github.io/datasets/waiting-lists/) provides reporting tables and a data dictionary.

## Run locally

Install [Quarto](https://quarto.org/docs/get-started/) and [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repository root, run:

```sh
uv run --locked quarto preview
```

Articles live in `posts/`, dataset pages in `datasets/`, and reusable dashboard embeds in `_includes/dashboards/`. The site configuration is in `_quarto.yml`.

## Publish

Commit and push source changes to `main`, then render and deploy the site to GitHub Pages:

```sh
uv run --locked quarto publish gh-pages
```

## License

See [LICENSE](LICENSE) and any licensing notes on individual articles or datasets.
