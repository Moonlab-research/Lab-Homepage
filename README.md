# CSULB AI Lab

## [Go to Homepage](https://moonlab-research.github.io/Lab-Homepage/)

## Website

The site runs as static HTML on GitHub Pages. The five pages share `assets/css/lab.css`. Edit course details, alumni, and lab contact information in `json_data/teaching.json`, `json_data/group.json`, and `json_data/contact.json`. To preview locally, run `python3 -m http.server` from the repository root and open `http://localhost:8000`.

Keep student and alumni email addresses, phone numbers, and other direct contact details out of the site and its public data. Use the faculty contact on the Contact page for lab inquiries.

The site's research focus is large language models as the lab's next direction, building on its work in interpretable machine learning and applied AI. The earlier publications remain in the research archive.

The language model illustration in `assets/img/llm-research.webp` and the earlier gait illustration in `assets/img/gait-research.webp` were made with the built-in image generation tool.

<details>
<summary>Language model illustration prompt</summary>

undefined

</details>

<details>
<summary>Gait illustration prompt</summary>

Use case: stylized-concept. A square editorial cover artwork for a university research group studying human gait with wearable sensors. A single full-body anonymous walking person clearly in profile, stepping toward the right, rendered as a high fidelity motion capture point cloud, luminous ice-blue and cobalt dots, with select tiny amber points at knees, ankles and wrist. Show a few delicate long exposure ribbons curving through space around the feet and legs, suggesting a signal over time. Elegant modern scientific journal cover aesthetic. Deep saturated midnight navy background (#101c38) across the whole image, subtle charcoal blue technical grid perspective floor and short discreet coordinate dash marks, faintly scattered points. The human form should read distinctly and have an authentic walking posture and occupy the center, entirely within generous margins. Strong monochromatic blue field with disciplined restrained golden yellow accents, no purple gradient, no extra people, no typography, no labels, no watermark, no border, no website mockup. A compelling original research concept illustration, not a clinical diagram.

</details>

## Research publications

The [Sync Google Scholar publications](.github/workflows/sync-scholar.yml) workflow runs daily and can also be started from the Actions tab. It updates `json_data/research.json` from [Jucheol Moon's Google Scholar profile](https://scholar.google.com/citations?user=0Yw0wbYAAAAJ&hl=en) and requests a rebuild of the existing GitHub Pages site. It uses the built-in GitHub Actions token and requires a repository that allows the workflow to push to the publishing branch.

The Research page reads `json_data/research.json` in file order. The sync matches papers by Scholar citation ID or title and stores them in Scholar publication order. Entries with `"Source": "Google Scholar"` have their listing fields refreshed from the profile. To keep manual edits to those fields, remove the entry's `Source` field. Existing abstracts and manually maintained entries are preserved. For papers without an existing abstract, the sync reads `Description` from the Scholar citation details. An incomplete profile response leaves the last successful snapshot in place. If a citation request fails, the publication list can still update with the descriptions already saved.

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
