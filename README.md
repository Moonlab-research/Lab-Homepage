# Lab Homepage

## [Go to Homepage](https://moonlab-research.github.io/Lab-Homepage/)

## Research publications

The [Sync Google Scholar publications](.github/workflows/sync-scholar.yml) workflow runs daily and can also be started from the Actions tab. It updates `json_data/research-scholar.json` from [Jucheol Moon's Google Scholar profile](https://scholar.google.com/citations?user=0Yw0wbYAAAAJ&hl=en) and requests a rebuild of the existing GitHub Pages site. It uses the built-in GitHub Actions token and requires a repository that allows the workflow to push to the publishing branch.

The Research page displays the Scholar list in publication order and keeps the abstracts and publisher links from `json_data/research.json` when titles match. It also displays any manually maintained entries that are absent from the profile. For papers without an existing abstract, the sync reads `Description` from the Scholar citation details. An incomplete profile response leaves the last successful snapshot in place. If a citation request fails, the publication list can still update with the descriptions already saved.

GitHub Actions uses the [SerpApi Google Scholar Author API](https://serpapi.com/google-scholar-author-api) for publication lists and citation details when `SERPAPI_API_KEY` is set as a repository secret under **Settings → Secrets and variables → Actions**. Set `SERPAPI_API_KEY` in the environment to use the same route locally. Without the key, the script requests the public Scholar profile directly, up to 100 entries per profile request. GitHub-hosted runners can receive HTTP 403 on that route.

To refresh the snapshot locally, run these commands in a Python virtual environment from the root of the repository.

```sh
python3 -m pip install -r scripts/requirements-scholar.txt
python3 scripts/sync_scholar.py
```

## Update Notice

#### Jan 21st 2024

- Now we can add thesis paper PDF` links into the Group page.
    - Need to add `thesis` parameter in `json_data/group.json`
    - The "Thesis Paper" button will show up regardless of the `thesis` parameter. But if there is no link provided, the button will be disabled.
    - This goes same to the "Learn More" button.

- Image profile for Group page is now available.

- Fixed Learn More button link issue.

- Removed the "Learn More" button on the Teaching page.


#### Jan 27th 2024

- Removed teaching page "LEARN MORE" button
- Changed text from "THESIS PAPER" -> to "THESIS"


## Github Deployment Guide

- The website is published by Github Pages
- Any changes on the code will be reflected in 5 - 10 mins on the actual website
- Sometimes if the code is not significant, the change won't be recognized by Github (e.g. Adding one or two lines on JavaScript files). 

    - I'm guessing it's because Github tries to avoid to waste its resources to build the website. Or their deployment structure has brutal caching system so that it can ignore unrecognizable changes.

    - Based on my experience, the best way to apply the changes are:
        1. Insert any link on any HTML.
        2. Modify the README.md
        3. Add some files.
