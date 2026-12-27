function escapePublicationText(value) {
    const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
    return String(value).replace(/[&<>"']/g, character => entities[character]);
}

function publicationUrl(value) {
    try {
        const url = new URL(value);
        return ["https:", "http:"].includes(url.protocol) ? url.href : null;
    } catch {
        return null;
    }
}

function publicationField(label, value, className = "") {
    return value ? `
        <article class="${className}">
            <h4>${label}</h4>
            <p>${escapePublicationText(value)}</p>
        </article>` : "";
}

function createResearchBox(publication) {
    const venue = publication.Journal ?? publication.Book ?? publication.Conference ??
        publication.Institution ?? publication.Venue;
    const link = publicationUrl(publication.Link);
    const column = "col-3 col-12-small";

    return `
    <section class="inner">
        <div class="content">
            <div class="inner">
                <header class="major" style="width: auto;">
                    <h2>${escapePublicationText(publication.Title)}</h2>
                </header>
                ${publicationField("Authors", publication.Authors)}
                ${publicationField("Description", publication.Description)}
                <div class="row">
                    ${publicationField("Journal / Conference", venue, column)}
                    ${publicationField("Publication Date", publication["Publication date"], column)}
                </div>
                ${link ? `<ul class="actions">
                    <li><a href="${escapePublicationText(link)}" class="button">Learn more</a></li>
                </ul>` : ""}
            </div>
        </div>
    </section>`;
}

function publicationTitleKey(title) {
    return title.normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
}

async function loadPublicationList(path) {
    const response = await fetch(path);
    if (!response.ok) {
        throw new Error(`Could not load ${path}: HTTP ${response.status}`);
    }
    const publications = await response.json();
    if (!Array.isArray(publications) || publications.some(item => typeof item?.Title !== "string")) {
        throw new Error(`Invalid publication list: ${path}`);
    }
    return publications;
}

async function renderResearchBoxes(id, filePath, scholarPath) {
    const [curated, scholar] = await Promise.all([
        loadPublicationList(filePath).catch(() => []),
        loadPublicationList(scholarPath).catch(() => []),
    ]);
    const curatedByTitle = new Map(curated.map(paper => [publicationTitleKey(paper.Title), paper]));
    const scholarTitles = new Set(scholar.map(paper => publicationTitleKey(paper.Title)));
    const publications = [
        ...scholar.map(paper => {
            const existing = curatedByTitle.get(publicationTitleKey(paper.Title));
            return { ...paper, ...existing, Description: existing?.Description || paper.Description };
        }),
        ...curated.filter(paper => !scholarTitles.has(publicationTitleKey(paper.Title))),
    ];

    document.getElementById(id).innerHTML = publications.length
        ? publications.map(createResearchBox).join("")
        : '<div class="inner"><p>The publication list is unavailable. See Google Scholar for publications.</p></div>';
}
