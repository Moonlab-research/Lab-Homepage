(() => {
    const recent = document.getElementById("recent-publications");
    const archive = document.getElementById("publications");
    if (!recent && !archive) return;

    const { escape, webUrl, loadData, renderList } = LabSite;
    const topics = {
        movement: /\b(gait|stride|insole|wearable|smartwatch)\b/i,
        wildlife: /\b(shark|sharks|dorsal fin)\b/i,
        transport: /\b(traffic|transportation|wheelchair|commuter|commuters|freeway|mobility)\b/i,
    };

    function venue(paper) {
        return paper.Journal ?? paper.Book ?? paper.Conference ?? paper.Institution ?? paper.Venue ?? "";
    }

    function dateValue(paper) {
        const [, year = "0", month = "0", day = "0"] =
            String(paper["Publication date"] ?? "").match(/^(\d{4})(?:[/-](\d{1,2}))?(?:[/-](\d{1,2}))?/) ?? [];
        return Number(year) * 10000 + Number(month) * 100 + Number(day);
    }

    function yearOf(paper) {
        const year = Math.floor(dateValue(paper) / 10000);
        return year ? String(year) : "";
    }

    function renderPublication(paper, showAbstract = true) {
        const url = webUrl(paper.Link);
        const title = escape(paper.Title);
        const journal = venue(paper);
        const date = String(paper["Publication date"] ?? "");
        const metadata = [journal && `<cite>${escape(journal)}</cite>`, showAbstract && date.length > 4 && escape(date)]
            .filter(Boolean).join(" · ");
        return `
            <article class="publication">
                <p class="publication-year">${escape(yearOf(paper))}</p>
                <div>
                    <h3>${url ? `<a href="${escape(url)}">${title} <span aria-hidden="true">↗</span></a>` : title}</h3>
                    ${paper.Authors ? `<p class="publication-authors">${escape(paper.Authors)}</p>` : ""}
                    ${metadata ? `<p class="publication-meta">${metadata}</p>` : ""}
                    ${showAbstract && paper.Description ? `<details class="abstract">
                        <summary>Abstract</summary>
                        <p>${escape(paper.Description)}</p>
                    </details>` : ""}
                </div>
            </article>`;
    }

    function setupArchive(papers) {
        const form = document.getElementById("publication-filters");
        const count = document.getElementById("publication-count");
        const search = form.elements.namedItem("q");
        const topic = form.elements.namedItem("topic");
        const year = form.elements.namedItem("year");

        const years = [...new Set(papers.map(yearOf).filter(Boolean))].sort((a, b) => Number(b) - Number(a));
        years.forEach(value => year.add(new Option(value, value)));

        const initial = new URLSearchParams(window.location.search);
        search.value = initial.get("q") ?? "";
        topic.value = Object.hasOwn(topics, initial.get("topic")) ? initial.get("topic") : "";
        year.value = years.includes(initial.get("year")) ? initial.get("year") : "";

        function render() {
            const query = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
            const matches = papers.filter(paper => {
                const index = [paper.Title, paper.Authors, venue(paper)].join(" ").toLowerCase();
                return (!year.value || yearOf(paper) === year.value) &&
                    (!topic.value || topics[topic.value].test(paper.Title)) &&
                    query.every(term => index.includes(term));
            });
            count.textContent = `${matches.length} of ${papers.length} publications`;
            renderList(archive, matches.length
                ? matches.map(paper => renderPublication(paper)).join("")
                : '<p class="state">No publications match those filters.</p>');
        }

        function updateFilters() {
            const url = new URL(window.location.href);
            [search, topic, year].forEach(field => {
                const value = field.value.trim();
                if (value) url.searchParams.set(field.name, value);
                else url.searchParams.delete(field.name);
            });
            history.replaceState(null, "", url);
            render();
        }

        form.addEventListener("submit", event => event.preventDefault());
        form.addEventListener("input", updateFilters);
        form.addEventListener("reset", event => {
            event.preventDefault();
            [search, topic, year].forEach(field => { field.value = ""; });
            updateFilters();
        });
        form.hidden = false;
        render();
    }

    async function initialize() {
        try {
            const papers = await loadData("json_data/research.json");
            if (!Array.isArray(papers) || !papers.length || papers.some(paper => typeof paper?.Title !== "string")) {
                throw new Error("Invalid publication list.");
            }

            if (recent) {
                const latest = [...papers].sort((a, b) => dateValue(b) - dateValue(a)).slice(0, 3);
                renderList(recent, latest.map(paper => renderPublication(paper, false)).join(""));
            }
            if (archive) setupArchive(papers);
        } catch {
            const message = '<p class="state">The publication list is unavailable. Visit <a href="https://scholar.google.com/citations?user=0Yw0wbYAAAAJ&amp;hl=en">Google Scholar</a> for publications.</p>';
            if (recent) renderList(recent, message);
            if (archive) renderList(archive, message);
        }
    }

    initialize();
})();
