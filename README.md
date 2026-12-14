# Agent Workbooks · 2027 planning and QC

Independent planning worksheets and photo inspection guides for 33 shopping agents. This repository builds 66 separate English static sites with 198 long-form articles.

[Builds and downloadable websites](https://github.com/jsss58959-eng/agent-workbooks-2027/actions)

## What the two editions cover

- **Spreadsheet 2027** gives readers a local calculator, a worked example and a CSV download. The year refers to the planning edition. All examples are illustrative and should be replaced with current quotes.
- **QC** helps readers decide which details to confirm in warehouse photos. Each guide has five specific checks, an editable photo request and a downloadable report. A checked item records the reader’s review only. No authenticity or product certification is implied.

Each edition includes independent analysis, source links, three related articles, a category browser and its own XML sitemap. Local edits stay in the reader’s browser. These resources are independent of the platforms. The optional shopping links lead to an external catalogue.

## Static build

Use a clean checkout with Python 3.11 or later. No Python packages or network calls are required.

```sh
python3 build.py
python3 audit.py
python3 -m http.server 8000 --directory dist
```

Open the local catalogue at http://localhost:8000/ to visit the generated sites. The downloadable artifact contains the catalogue and complete site folders. Proposed hostnames are examples only. The catalogue is a preview and carries a noindex directive.

## Publishing a single site

Use a GitHub Pages root repository you control. Each distinct default hostname belongs to an individual user or organization. Select one template and supply its actual owner.

```sh
python3 build.py --site kakobuy-qc --owner YOUR-GITHUB-OWNER
```

Copy the contents of `publish/` to the root of that owner's Pages repository. The selected build updates its canonical tags, social metadata, structured data, sitemap and crawl directives. Only publish to a verified owner. Verify the site with Google and Bing and submit its own sitemap after the site responds correctly.

The default build only assembles and checks the folders. It never redirects or replaces another Pages site. A successful build does not imply that a hostname has been registered, deployed or indexed.

## Editorial and design files

The editorial JSON contains the case studies, source references and tool data. The layout engine composes independently designed covers, work areas and reading views. Website images and local fonts are bundled as encoded resources and decoded at build time. Font license text is distributed with every site. Original travel illustrations are decorative, not QC evidence.
