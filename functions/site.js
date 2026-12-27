const LabSite = (() => {
    document.documentElement.classList.add("js");
    const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

    function escape(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => entities[character]);
    }

    function webUrl(value, allowRelative = false) {
        if (typeof value !== "string" || !value.trim()) return null;
        try {
            const url = new URL(value, allowRelative ? document.baseURI : undefined);
            return ["http:", "https:"].includes(url.protocol) ? url.href : null;
        } catch {
            return null;
        }
    }

    async function loadData(path) {
        const response = await fetch(path);
        if (!response.ok) throw new Error(`Could not load ${path}: HTTP ${response.status}`);
        return response.json();
    }

    function renderList(container, markup) {
        container.innerHTML = markup;
        container.removeAttribute("aria-busy");
    }

    function setupMenu() {
        const header = document.querySelector(".header-inner");
        const button = header?.querySelector(".menu-toggle");
        const nav = document.getElementById("site-nav");
        if (!button || !nav) return;

        function setMenu(open) {
            button.setAttribute("aria-expanded", String(open));
            nav.toggleAttribute("data-collapsed", !open);
        }

        header.setAttribute("data-collapsible", "");
        button.hidden = false;
        setMenu(false);
        button.addEventListener("click", () => setMenu(button.getAttribute("aria-expanded") !== "true"));
        header.addEventListener("keydown", event => {
            if (event.key === "Escape" && button.getAttribute("aria-expanded") === "true") {
                setMenu(false);
                button.focus();
            }
        });
        nav.addEventListener("click", event => {
            if (event.target.closest("a")) setMenu(false);
        });
        window.matchMedia("(max-width: 700px)").addEventListener("change", () => setMenu(false));
    }

    function renderMember(member) {
        const name = member.name ?? "";
        const initials = name.trim().split(/\s+/).slice(0, 2).map(word => word[0] ?? "").join("");
        const image = webUrl(member.image, true);
        const profile = webUrl(member.link);
        const thesis = webUrl(member.thesis, true);

        return `
            <article class="member-card">
                <div class="member-portrait" aria-hidden="true">
                    <span>${escape(initials)}</span>
                    ${image ? `<img src="${escape(image)}" alt="" width="68" height="68" loading="lazy">` : ""}
                </div>
                <h3>${escape(name)}</h3>
                ${member.description ? `<p>${escape(member.description)}</p>` : ""}
                ${profile || thesis ? `<div class="actions">
                    ${profile ? `<a class="text-link" href="${escape(profile)}" aria-label="${escape(name)} profile">Profile <span aria-hidden="true">↗</span></a>` : ""}
                    ${thesis ? `<a class="text-link" href="${escape(thesis)}" aria-label="${escape(name)} thesis">Thesis <span aria-hidden="true">↗</span></a>` : ""}
                </div>` : ""}
            </article>`;
    }

    async function setupMembers() {
        const container = document.getElementById("members");
        if (!container) return;

        const form = document.getElementById("member-filters");
        const search = form.elements.namedItem("q");
        const degree = form.elements.namedItem("degree");
        const count = document.getElementById("member-count");
        const degreeOf = member => member.description?.match(/\b[MB]\.S\./)?.[0] ?? "";

        try {
            const { data } = await loadData("json_data/group.json");
            if (!Array.isArray(data)) throw new Error("Invalid alumni data.");
            const degrees = [...new Set(data.map(degreeOf).filter(Boolean))].sort();
            degrees.forEach(value => degree.add(new Option(value, value)));

            container.addEventListener("error", event => {
                if (event.target instanceof HTMLImageElement) event.target.remove();
            }, true);

            function render() {
                const query = search.value.toLowerCase().trim();
                const matches = data.filter(member =>
                    (!degree.value || degreeOf(member) === degree.value) &&
                    `${member.name} ${member.description ?? ""}`.toLowerCase().includes(query)
                );
                count.textContent = `${matches.length} of ${data.length} alumni`;
                renderList(container, matches.length
                    ? matches.map(renderMember).join("")
                    : '<p class="state">No people match those filters.</p>');
            }

            form.addEventListener("submit", event => event.preventDefault());
            form.addEventListener("input", render);
            form.addEventListener("reset", event => {
                event.preventDefault();
                search.value = "";
                degree.value = "";
                render();
            });
            form.hidden = false;
            render();
        } catch {
            renderList(container, '<p class="state">The alumni list could not be loaded.</p>');
        }
    }

    async function setupCourses() {
        const container = document.getElementById("courses");
        if (!container) return;

        try {
            const { data } = await loadData("json_data/teaching.json");
            if (!Array.isArray(data)) throw new Error("Invalid course data.");
            renderList(container, data.map(course => {
                const url = webUrl(course.link, true);
                return `<article class="course-card">
                    <p class="course-code">${escape(course.subtitle)}</p>
                    <h3>${escape(course.title)}</h3>
                    <p>${escape(course.description)}</p>
                    ${url ? `<a class="text-link" href="${escape(url)}">Course information <span aria-hidden="true">↗</span></a>` : ""}
                </article>`;
            }).join("") || '<p class="state">No courses are listed.</p>');
        } catch {
            renderList(container, '<p class="state">The course list could not be loaded.</p>');
        }
    }

    async function setupContact() {
        const emailLink = document.getElementById("contact-email");
        if (!emailLink) return;

        try {
            const { email, phone, office, address, social } = await loadData("json_data/contact.json");
            if (typeof email === "string" && /^[^\s@]+@[^\s@]+$/.test(email)) {
                emailLink.href = `mailto:${email}`;
                emailLink.textContent = email;
            }
            if (typeof phone === "string") {
                const digits = phone.replace(/\D/g, "").replace(/^1(?=\d{10}$)/, "");
                if (digits.length === 10) {
                    const phoneLink = document.getElementById("contact-phone");
                    phoneLink.href = `tel:+1${digits}`;
                    phoneLink.textContent = `(${digits.slice(0, 3)}) ${digits.slice(3, 6)}-${digits.slice(6)}`;
                }
            }
            if (office) document.getElementById("contact-office").textContent = office;
            if (Array.isArray(address) && address.length) {
                const [street, ...city] = address;
                document.getElementById("contact-address").innerHTML = [street, city.join(" ")]
                    .filter(Boolean).map(escape).join("<br>");
                const query = encodeURIComponent(`California State University Long Beach, ${address.join(" ")}`);
                document.getElementById("contact-directions").href = `https://www.google.com/maps/search/?api=1&query=${query}`;
            }
            const linkedIn = webUrl(social?.linkedIn);
            if (linkedIn) {
                const link = document.getElementById("contact-linkedin");
                link.href = linkedIn;
                link.hidden = false;
            }
        } catch {
            // The static contact details remain available if the JSON request fails.
        }
    }

    setupMenu();
    setupMembers();
    setupCourses();
    setupContact();
    return { escape, webUrl, loadData, renderList };
})();
