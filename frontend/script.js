// ==========================================
// WORKSPACE STATE
// ==========================================

const SAVED_QUERIES = {
    metrics: "Using the earnings transcript, create a markdown table with columns: Financial Metric, Value, and Evidence / Quote from Transcript.",
    guidance: "What guidance, business outlook, and forward-looking commentary did management provide?",
    margins: "What were the key margin drivers, cost trends, and profitability factors discussed in the call?",
    risks: "Summarize all key risks, uncertainties, and headwinds highlighted by management.",
    compare: "Compare financial performance and key metrics across the selected companies or quarters."
};

let allDocuments = [];
let activeDocumentName = null;
let scopedDocumentName = null;
let transcriptRequestSeq = 0;
const transcriptCache = new Map();

// ==========================================
// UTILITIES
// ==========================================

function escapeHtml(text) {
    return String(text ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function focusSection(sectionId) {
    const el = document.getElementById(sectionId);
    if (!el) return;

    el.scrollIntoView({ behavior: "smooth", block: "nearest" });
    el.classList.add("highlight-flash");
    setTimeout(() => el.classList.remove("highlight-flash"), 900);

    if (sectionId === "uploadCard") {
        const companyInput = document.getElementById("company");
        if (companyInput) companyInput.focus({ preventScroll: true });
    } else if (sectionId === "questionsCard") {
        const composer = document.getElementById("questionComposer");
        if (composer) composer.focus({ preventScroll: true });
    }

    const sidebar = document.getElementById("sidebar");
    if (sidebar) sidebar.classList.remove("open");
}

function getSelectedFilters() {
    const companyFilter = document.getElementById("companyFilter");
    const quarterFilter = document.getElementById("quarterFilter");
    return {
        company: companyFilter ? companyFilter.value : "",
        quarter: quarterFilter ? quarterFilter.value : ""
    };
}

function getFilteredDocuments() {
    const { company, quarter } = getSelectedFilters();
    return allDocuments.filter((doc) => {
        if (company && doc.company !== company) return false;
        if (quarter && doc.quarter !== quarter) return false;
        return true;
    });
}

// ==========================================
// 1. LOAD DOCUMENTS & SYNC WORKSPACE
// ==========================================

async function loadDocuments() {
    const companyFilter = document.getElementById("companyFilter");
    const quarterFilter = document.getElementById("quarterFilter");
    const status = document.getElementById("status");

    const prevCompany = companyFilter.value;
    const prevQuarter = quarterFilter.value;

    try {
        const response = await fetch("/documents");
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to load documents");
        }

        allDocuments = data.documents || [];

        const companies = [
            ...new Set(
                allDocuments
                    .map((doc) => doc.company)
                    .filter((value) => value && value !== "Not specified")
            )
        ];

        const quarters = [
            ...new Set(
                allDocuments
                    .map((doc) => doc.quarter)
                    .filter((value) => value && value !== "Not specified")
            )
        ];

        // Populate Company Filter
        companyFilter.innerHTML = '<option value="">All Companies</option>';
        companies.forEach((company) => {
            const option = document.createElement("option");
            option.value = company;
            option.textContent = company;
            companyFilter.appendChild(option);
        });
        companyFilter.value = companies.includes(prevCompany) ? prevCompany : "";

        // Populate Quarter Filter
        quarterFilter.innerHTML = '<option value="">All Quarters</option>';
        quarters.forEach((quarter) => {
            const option = document.createElement("option");
            option.value = quarter;
            option.textContent = quarter;
            quarterFilter.appendChild(option);
        });
        quarterFilter.value = quarters.includes(prevQuarter) ? prevQuarter : "";

        // Update Counts
        document.getElementById("topbarDocCount").textContent =
            `${allDocuments.length} Indexed`;
        document.getElementById("libraryCountBadge").textContent =
            `${allDocuments.length} ${allDocuments.length === 1 ? "Document" : "Documents"}`;

        renderQuarterPills(quarters);

        const matching = getFilteredDocuments();
        const stillExists = matching.some(
            (doc) => doc.document_name === activeDocumentName
        );

        if (stillExists && activeDocumentName) {
            if (scopedDocumentName && !matching.some((d) => d.document_name === scopedDocumentName)) {
                scopedDocumentName = activeDocumentName;
            }
            renderSidebarDocuments();
            renderDocumentLibrary();
            updateContextChips();
            await loadTranscript(activeDocumentName);
        } else if (matching.length > 0) {
            await selectDocument(matching[0].document_name, true);
        } else {
            activeDocumentName = null;
            scopedDocumentName = null;
            renderSidebarDocuments();
            renderDocumentLibrary();
            updateContextChips();
            renderEmptyTranscript();
        }

        status.textContent = `${allDocuments.length} indexed documents ready.`;
    } catch (error) {
        status.textContent = "Error loading documents: " + error.message;
    }
}

function renderQuarterPills(quartersList) {
    const container = document.getElementById("quarterPills");
    const quarterFilter = document.getElementById("quarterFilter");
    if (!container) return;

    const quarters = quartersList || [
        ...new Set(
            allDocuments
                .map((doc) => doc.quarter)
                .filter((q) => q && q !== "Not specified")
        )
    ];

    container.innerHTML = "";

    const makePill = (label, value) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className =
            "quarter-pill-btn" + (quarterFilter.value === value ? " active" : "");
        btn.textContent = label;
        btn.onclick = () => {
            quarterFilter.value = value;
            onFilterChange();
        };
        return btn;
    };

    container.appendChild(makePill("All", ""));
    quarters.forEach((q) => container.appendChild(makePill(q, q)));
}

function renderSidebarDocuments() {
    const container = document.getElementById("sidebarCompanies");
    const searchInput = document.getElementById("sidebarSearch");
    if (!container) return;

    const query = (searchInput?.value || "").trim().toLowerCase();

    const filtered = allDocuments.filter((doc) => {
        if (!query) return true;
        return (
            (doc.display_name || "").toLowerCase().includes(query) ||
            (doc.company || "").toLowerCase().includes(query) ||
            (doc.quarter || "").toLowerCase().includes(query)
        );
    });

    if (filtered.length === 0) {
        container.innerHTML = '<div class="sidebar-empty">No matching transcripts</div>';
        return;
    }

    const groups = new Map();
    filtered.forEach((doc) => {
        const key = doc.company || "Unspecified";
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key).push(doc);
    });

    container.innerHTML = "";

    groups.forEach((docs, company) => {
        const groupTitle = document.createElement("div");
        groupTitle.className = "company-group-title";
        groupTitle.textContent = company;
        container.appendChild(groupTitle);

        docs.forEach((doc) => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className =
                "doc-nav-item" +
                (doc.document_name === activeDocumentName ? " active" : "");
            btn.onclick = () => selectDocument(doc.document_name, true);

            const nameSpan = document.createElement("span");
            nameSpan.className = "doc-nav-name";
            nameSpan.textContent = doc.display_name;

            const quarterSpan = document.createElement("span");
            quarterSpan.className = "doc-nav-quarter";
            quarterSpan.textContent = doc.quarter || "N/A";

            btn.appendChild(nameSpan);
            btn.appendChild(quarterSpan);
            container.appendChild(btn);
        });
    });
}

function renderDocumentLibrary() {
    const tbody = document.getElementById("libraryTableBody");
    if (!tbody) return;

    if (allDocuments.length === 0) {
        tbody.innerHTML =
            '<tr><td colspan="6" class="table-empty">No indexed documents found. Upload a PDF above to begin.</td></tr>';
        return;
    }

    tbody.innerHTML = "";

    allDocuments.forEach((doc) => {
        const tr = document.createElement("tr");
        if (doc.document_name === activeDocumentName) {
            tr.className = "active-row";
        }
        tr.onclick = () => selectDocument(doc.document_name, true);

        const shortCode = (doc.company || doc.display_name || "EC")
            .replace(/[^A-Za-z0-9]/g, "")
            .slice(0, 2)
            .toUpperCase() || "EC";

        tr.innerHTML = `
            <td>
                <div class="table-doc-cell">
                    <span class="doc-badge-icon">${escapeHtml(shortCode)}</span>
                    <span>${escapeHtml(doc.display_name)}</span>
                </div>
            </td>
            <td>${escapeHtml(doc.company || "Not specified")}</td>
            <td>${escapeHtml(doc.quarter || "Not specified")}</td>
            <td class="align-right tabular">${doc.total_pages ?? "—"}</td>
            <td class="align-right tabular">${doc.total_chunks ?? "—"}</td>
            <td class="align-right">
                <span class="status-pill-indexed">● Indexed</span>
            </td>
        `;

        tbody.appendChild(tr);
    });
}

function updateContextChips() {
    const container = document.getElementById("contextChips");
    if (!container) return;

    const { company, quarter } = getSelectedFilters();
    container.innerHTML = "";

    const addChip = (label, onClear) => {
        const chip = document.createElement("span");
        chip.className = "context-chip";
        chip.textContent = label;
        if (onClear) {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.textContent = "×";
            btn.title = "Clear filter";
            btn.onclick = onClear;
            chip.appendChild(btn);
        }
        container.appendChild(chip);
    };

    if (scopedDocumentName) {
        const doc = allDocuments.find((d) => d.document_name === scopedDocumentName);
        const docLabel = doc ? doc.display_name : scopedDocumentName;
        addChip(`Doc: ${docLabel}`, () => {
            scopedDocumentName = null;
            updateContextChips();
        });
    }

    if (company) {
        addChip(`Company: ${company}`, () => {
            document.getElementById("companyFilter").value = "";
            onFilterChange();
        });
    } else if (!scopedDocumentName) {
        addChip("All Companies", null);
    }

    if (quarter) {
        addChip(`Quarter: ${quarter}`, () => {
            document.getElementById("quarterFilter").value = "";
            onFilterChange();
        });
    } else if (!scopedDocumentName) {
        addChip("All Quarters", null);
    }
}

async function selectDocument(documentName, syncFilters = true) {
    activeDocumentName = documentName;
    scopedDocumentName = documentName;

    const doc = allDocuments.find((d) => d.document_name === documentName);

    if (syncFilters && doc) {
        const companyFilter = document.getElementById("companyFilter");
        const quarterFilter = document.getElementById("quarterFilter");

        const targetCompany =
            doc.company && doc.company !== "Not specified" ? doc.company : "";
        const targetQuarter =
            doc.quarter && doc.quarter !== "Not specified" ? doc.quarter : "";

        companyFilter.value = [...companyFilter.options].some(
            (o) => o.value === targetCompany
        )
            ? targetCompany
            : "";

        quarterFilter.value = [...quarterFilter.options].some(
            (o) => o.value === targetQuarter
        )
            ? targetQuarter
            : "";

        renderQuarterPills();
    }

    updateContextChips();
    renderSidebarDocuments();
    renderDocumentLibrary();
    applyImmediateStats(doc);
    await loadTranscript(documentName);
}

async function onFilterChange() {
    renderQuarterPills();

    const matching = getFilteredDocuments();
    if (matching.length === 1) {
        await selectDocument(matching[0].document_name, false);
        return;
    }

    if (matching.length > 1) {
        scopedDocumentName = null;
        const keepCurrent = matching.some(
            (doc) => doc.document_name === activeDocumentName
        );
        const target = keepCurrent ? activeDocumentName : matching[0].document_name;
        activeDocumentName = target;
        updateContextChips();
        renderSidebarDocuments();
        renderDocumentLibrary();
        applyImmediateStats(matching.find((d) => d.document_name === target));
        await loadTranscript(target);
        return;
    }

    activeDocumentName = null;
    scopedDocumentName = null;
    updateContextChips();
    renderSidebarDocuments();
    renderDocumentLibrary();
    renderEmptyTranscript();
}

// ==========================================
// 2. TRANSCRIPT VIEWER & DOCUMENT STATS
// ==========================================

function applyImmediateStats(doc) {
    if (!doc) return;
    const badgeText =
        doc.company && doc.company !== "Not specified"
            ? doc.company
            : doc.display_name;
    document.getElementById("statsDocBadge").textContent = badgeText;
    document.getElementById("statsCompany").textContent =
        doc.company || "Not specified";
    document.getElementById("statsQuarter").textContent =
        doc.quarter || "Not specified";
    document.getElementById("statsChunks").textContent =
        doc.total_chunks !== undefined ? String(doc.total_chunks) : "—";
    document.getElementById("statsPages").textContent =
        doc.total_pages !== undefined ? String(doc.total_pages) : "—";
    document.getElementById("statsSource").textContent =
        doc.source_file || doc.display_name || "—";
}

function renderEmptyTranscript() {
    document.getElementById("transcriptMeta").textContent = "No matching document";
    document.getElementById("transcriptBody").innerHTML =
        '<div class="empty-state">No transcript matches the current company/quarter filter.</div>';

    document.getElementById("statsDocBadge").textContent = "NONE";
    document.getElementById("statsCompany").textContent = "—";
    document.getElementById("statsQuarter").textContent = "—";
    document.getElementById("statsChunks").textContent = "—";
    document.getElementById("statsPages").textContent = "—";
    document.getElementById("statsSource").textContent = "—";
}

function formatTranscriptHtml(rawText) {
    if (!rawText || !rawText.trim()) {
        return '<div class="empty-state">Transcript text is empty.</div>';
    }

    const lines = rawText.split(/\r?\n/);
    let html = "";
    let currentParagraph = [];

    const flushParagraph = () => {
        if (currentParagraph.length === 0) return;
        const text = currentParagraph.join(" ").trim();
        currentParagraph = [];
        if (!text) return;

        const speakerMatch = text.match(/^([A-Z][A-Za-z0-9.,\s'&-]{1,48}):\s+(.+)$/);
        if (speakerMatch) {
            html += `<div class="transcript-block">
                <span class="transcript-speaker">${escapeHtml(speakerMatch[1])}:</span>
                <span>${escapeHtml(speakerMatch[2])}</span>
            </div>`;
        } else {
            html += `<div class="transcript-block">${escapeHtml(text)}</div>`;
        }
    };

    lines.forEach((rawLine) => {
        const line = rawLine.trim();
        if (!line) {
            flushParagraph();
            return;
        }

        const pageMatch = line.match(/^---\s*PAGE\s+(\d+)\s*---$/i);
        if (pageMatch) {
            flushParagraph();
            html += `<div class="transcript-page-divider">PAGE ${escapeHtml(pageMatch[1])}</div>`;
            return;
        }

        if (/^[A-Z][A-Za-z0-9.,\s'&-]{1,48}:\s+/.test(line)) {
            flushParagraph();
        }
        currentParagraph.push(line);
    });

    flushParagraph();
    return html;
}

async function loadTranscript(documentName, forceRefresh = false) {
    const seq = ++transcriptRequestSeq;
    const transcriptBody = document.getElementById("transcriptBody");
    const transcriptMeta = document.getElementById("transcriptMeta");

    try {
        let data = !forceRefresh ? transcriptCache.get(documentName) : null;

        if (!data) {
            transcriptBody.innerHTML =
                '<div class="empty-state">Loading transcript...</div>';
            const response = await fetch(
                `/transcript/${encodeURIComponent(documentName)}`
            );
            data = await response.json();
            if (!response.ok) {
                throw new Error(data.detail || "Unable to load transcript");
            }
            transcriptCache.set(documentName, data);
        }

        // Ignore stale responses if the user selected another document
        if (seq !== transcriptRequestSeq || documentName !== activeDocumentName) {
            return;
        }

        transcriptMeta.textContent =
            `${data.total_pages ?? 0} Pages · ${data.total_chunks ?? 0} Chunks`;

        transcriptBody.innerHTML = `
            <div class="transcript-doc-meta">
                ${escapeHtml(data.company || "Not specified")} ·
                ${escapeHtml(data.quarter || "Not specified")} ·
                ${escapeHtml(data.source_file || data.display_name)}
            </div>
            ${formatTranscriptHtml(data.transcript_text)}
        `;

        const badgeText =
            data.company && data.company !== "Not specified"
                ? data.company
                : data.display_name;
        document.getElementById("statsDocBadge").textContent = badgeText;
        document.getElementById("statsCompany").textContent =
            data.company || "Not specified";
        document.getElementById("statsQuarter").textContent =
            data.quarter || "Not specified";
        document.getElementById("statsChunks").textContent =
            String(data.total_chunks ?? "—");
        document.getElementById("statsPages").textContent =
            String(data.total_pages ?? "—");
        document.getElementById("statsSource").textContent =
            data.source_file || data.display_name || "—";
    } catch (error) {
        if (seq !== transcriptRequestSeq || documentName !== activeDocumentName) {
            return;
        }
        transcriptBody.innerHTML =
            `<div class="empty-state">Error loading transcript: ${escapeHtml(error.message)}</div>`;
    }
}

function refreshActiveTranscript() {
    if (activeDocumentName) {
        loadTranscript(activeDocumentName, true);
    } else {
        loadDocuments();
    }
}

// ==========================================
// 3. QUESTION COMPOSER & SAVED TEMPLATES
// ==========================================

function applySavedQuery(key) {
    const text = SAVED_QUERIES[key];
    if (!text) return;

    const composer = document.getElementById("questionComposer");
    if (composer) {
        composer.value = text;
        composer.focus();
    }
}

function clearQuestionComposer() {
    const composer = document.getElementById("questionComposer");
    if (composer) {
        composer.value = "";
        composer.focus();
    }
}

function runComposerQuestions() {
    const composer = document.getElementById("questionComposer");
    const text = composer ? composer.value.trim() : "";
    if (!text) return;

    askQuestion(text);
}

// ==========================================
// 4. UPLOAD AND PROCESS PDF
// ==========================================

let droppedPdfFile = null;

function setUploadStatus(message, type = "") {
    const uploadStatus = document.getElementById("uploadStatus");
    if (!uploadStatus) return;
    uploadStatus.textContent = message;
    uploadStatus.className = "upload-status-text" + (type ? ` status-${type}` : "");
}

function updateSelectedFileUI(file) {
    const label = document.getElementById("fileNameDisplay");
    const dropzone = document.getElementById("fileDropzone");
    if (label) {
        label.textContent = file
            ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)`
            : "Choose or drop an earnings call PDF";
    }
    if (dropzone) {
        dropzone.classList.toggle("has-file", Boolean(file));
    }
}

async function uploadDocument() {
    const fileInput = document.getElementById("pdfFile");
    const companyInput = document.getElementById("company");
    const quarterInput = document.getElementById("quarter");

    const uploadButton = document.getElementById("uploadButton");

    const file = fileInput.files[0] || droppedPdfFile;
    const company = companyInput.value.trim();
    const quarter = quarterInput.value.trim();

    if (!file) {
        setUploadStatus("Please select a PDF file.", "error");
        return;
    }

    if (!company || !quarter) {
        setUploadStatus("Please enter company and quarter.", "error");
        return;
    }

    if (!file.name.toLowerCase().endsWith(".pdf")) {
        setUploadStatus("Only PDF files are allowed.", "error");
        return;
    }

    try {
        uploadButton.disabled = true;
        setUploadStatus(
            "Uploading PDF, extracting text, and indexing in FAISS...",
            "loading"
        );

        const formData = new FormData();
        formData.append("file", file);
        formData.append("company", company);
        formData.append("quarter", quarter);

        const response = await fetch("/upload", {
            method: "POST",
            body: formData
        });

        const rawText = await response.text();
        let data = {};
        try {
            data = rawText ? JSON.parse(rawText) : {};
        } catch {
            data = { detail: rawText || `Upload failed (HTTP ${response.status})` };
        }

        if (!response.ok) {
            throw new Error(data.detail || `Upload failed (HTTP ${response.status})`);
        }

        setUploadStatus(
            `${data.filename} indexed (${data.total_chunks} chunks).`,
            "success"
        );

        transcriptCache.clear();
        await loadDocuments();

        const uploadedStem = file.name.replace(/\.pdf$/i, "");
        const targetName =
            data.document_name ||
            allDocuments.find(
                (d) =>
                    d.document_name === uploadedStem ||
                    (d.company === company && d.quarter === quarter)
            )?.document_name;

        if (targetName) {
            await selectDocument(targetName, true);
        }

        fileInput.value = "";
        droppedPdfFile = null;
        companyInput.value = "";
        quarterInput.value = "";
        updateSelectedFileUI(null);
    } catch (error) {
        setUploadStatus(error.message || "Upload failed.", "error");
    } finally {
        uploadButton.disabled = false;
    }
}

// ==========================================
// 5. COPILOT CHAT & SAFE MARKDOWN RENDERER
// ==========================================

function formatInlineMarkdown(escapedLine) {
    return escapedLine
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/\*([^*]+)\*/g, "<em>$1</em>");
}

function renderMarkdown(markdownText) {
    const escaped = escapeHtml(markdownText || "");
    const lines = escaped.split(/\r?\n/);

    let html = "";
    let i = 0;

    while (i < lines.length) {
        const line = lines[i].trim();

        if (!line) {
            i++;
            continue;
        }

        if (
            line.startsWith("|") &&
            i + 1 < lines.length &&
            /^\|[\s:|-]+\|?$/.test(lines[i + 1].trim())
        ) {
            const parseRow = (rowStr) =>
                rowStr
                    .replace(/^\|/, "")
                    .replace(/\|$/, "")
                    .split("|")
                    .map((cell) => formatInlineMarkdown(cell.trim()));

            const headers = parseRow(line);
            i += 2;

            const rows = [];
            while (i < lines.length && lines[i].trim().startsWith("|")) {
                rows.push(parseRow(lines[i].trim()));
                i++;
            }

            html += '<div class="md-table-wrap"><table class="md-table"><thead><tr>';
            headers.forEach((h) => {
                html += `<th>${h}</th>`;
            });
            html += "</tr></thead><tbody>";
            rows.forEach((r) => {
                html += "<tr>";
                headers.forEach((_, idx) => {
                    html += `<td>${r[idx] ?? ""}</td>`;
                });
                html += "</tr>";
            });
            html += "</tbody></table></div>";
            continue;
        }

        const headingMatch = line.match(/^(#{1,4})\s+(.+)$/);
        if (headingMatch) {
            const tag = headingMatch[1].length <= 3 ? "h3" : "h4";
            html += `<${tag}>${formatInlineMarkdown(headingMatch[2])}</${tag}>`;
            i++;
            continue;
        }

        if (/^[-*•]\s+/.test(line)) {
            html += "<ul>";
            while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
                const item = lines[i].trim().replace(/^[-*•]\s+/, "");
                html += `<li>${formatInlineMarkdown(item)}</li>`;
                i++;
            }
            html += "</ul>";
            continue;
        }

        if (/^\d+\.\s+/.test(line)) {
            html += "<ol>";
            while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
                const item = lines[i].trim().replace(/^\d+\.\s+/, "");
                html += `<li>${formatInlineMarkdown(item)}</li>`;
                i++;
            }
            html += "</ol>";
            continue;
        }

        html += `<p>${formatInlineMarkdown(line)}</p>`;
        i++;
    }

    return html || "<p>No answer generated.</p>";
}

function clearCopilotChat() {
    const messages = document.getElementById("copilotMessages");
    const status = document.getElementById("status");
    if (!messages) return;

    messages.innerHTML = `
        <div class="copilot-welcome">
            <div class="welcome-title">Ready to analyze earnings transcripts</div>
            <p class="welcome-subtitle">
                Select a company or quarter filter, click a document in the library, or ask a question below. Answers are grounded strictly in retrieved FAISS chunks.
            </p>
            <div class="welcome-starters">
                <button type="button" class="starter-pill" onclick="sendPresetQuestion('Summarize the key financial metrics and numbers in a markdown table with citations.')">
                    Create financial metrics table
                </button>
                <button type="button" class="starter-pill" onclick="sendPresetQuestion('What guidance, outlook, and risks did management highlight?')">
                    Summarize guidance &amp; risks
                </button>
            </div>
        </div>
    `;
    if (status) status.textContent = "Ready";
}

function sendPresetQuestion(promptText) {
    askQuestion(promptText);
}

async function askQuestion(overrideQuestion = null) {
    const questionInput = document.getElementById("question");
    const askButton = document.getElementById("askButton");
    const status = document.getElementById("status");
    const messages = document.getElementById("copilotMessages");

    const question =
        typeof overrideQuestion === "string"
            ? overrideQuestion.trim()
            : questionInput.value.trim();

    if (!question) {
        status.textContent = "Please enter a question.";
        return;
    }

    const { company, quarter } = getSelectedFilters();

    const welcome = messages.querySelector(".copilot-welcome");
    if (welcome) welcome.remove();

    const userWrap = document.createElement("div");
    userWrap.className = "msg-user-wrap";
    const userBubble = document.createElement("div");
    userBubble.className = "msg-user-bubble";
    userBubble.textContent = question;
    userWrap.appendChild(userBubble);
    messages.appendChild(userWrap);

    if (typeof overrideQuestion !== "string") {
        questionInput.value = "";
        questionInput.style.height = "auto";
    }

    const assistantWrap = document.createElement("div");
    assistantWrap.className = "msg-assistant";
    assistantWrap.innerHTML =
        '<div class="assistant-answer-body"><p>Searching transcripts and generating answer...</p></div>';
    messages.appendChild(assistantWrap);
    messages.scrollTop = messages.scrollHeight;

    try {
        askButton.disabled = true;
        status.textContent = scopedDocumentName
            ? `Searching ${scopedDocumentName} & querying Gemini...`
            : "Searching FAISS vectors & querying Gemini...";

        const response = await fetch("/ask", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question,
                company: company || null,
                quarter: quarter || null,
                document_name: scopedDocumentName || null
            })
        });

        const data = await response.json();

        if (!response.ok) {
            const errorMessage =
                typeof data.detail === "string"
                    ? data.detail
                    : JSON.stringify(data.detail || data);
            throw new Error(errorMessage || "Unable to generate answer");
        }

        assistantWrap.innerHTML = "";

        const sources = data.sources || [];
        if (sources.length > 0) {
            const details = document.createElement("details");
            details.className = "reasoning-details";

            const summary = document.createElement("summary");
            summary.innerHTML = `<span>Retrieved ${sources.length} transcript chunks (FAISS)</span><span>View sources ▾</span>`;
            details.appendChild(summary);

            const sourcesList = document.createElement("div");
            sourcesList.className = "sources-list";

            sources.forEach((source, index) => {
                const card = document.createElement("div");
                card.className = "source-card";

                const scoreText =
                    source.similarity_score !== undefined
                        ? `Similarity: ${Number(source.similarity_score).toFixed(4)}`
                        : "";

                const sourceDocLabel =
                    source.source_file || source.document_name || "Unknown source";

                card.innerHTML = `
                    <div class="source-card-header">
                        <span>Source ${index + 1} · ${escapeHtml(sourceDocLabel)}</span>
                        <span class="tabular">${escapeHtml(scoreText)}</span>
                    </div>
                    <div class="source-meta">
                        ${escapeHtml(source.company || "Unknown")} ·
                        ${escapeHtml(source.quarter || "Unknown")} ·
                        Page ${escapeHtml(source.page_number ?? "?")}
                    </div>
                    <div class="source-excerpt">${escapeHtml(source.text || "")}</div>
                `;
                sourcesList.appendChild(card);
            });

            details.appendChild(sourcesList);
            assistantWrap.appendChild(details);
        }

        const answerBody = document.createElement("div");
        answerBody.className = "assistant-answer-body";
        answerBody.innerHTML = renderMarkdown(data.answer);
        assistantWrap.appendChild(answerBody);

        status.textContent = "Answer generated successfully.";
    } catch (error) {
        assistantWrap.innerHTML = `<div class="assistant-answer-body"><p>Unable to generate answer: ${escapeHtml(error.message)}</p></div>`;
        status.textContent = "Error: " + error.message;
    } finally {
        askButton.disabled = false;
        messages.scrollTop = messages.scrollHeight;
    }
}

// ==========================================
// 6. INITIALIZE APPLICATION & EVENTS
// ==========================================

document.addEventListener("DOMContentLoaded", () => {
    loadDocuments();

    const companyFilter = document.getElementById("companyFilter");
    const quarterFilter = document.getElementById("quarterFilter");
    const sidebarSearch = document.getElementById("sidebarSearch");
    const pdfFileInput = document.getElementById("pdfFile");
    const questionInput = document.getElementById("question");
    const toggleSidebarBtn = document.getElementById("toggleSidebarBtn");
    const toggleCopilotBtn = document.getElementById("toggleCopilotBtn");

    if (companyFilter) companyFilter.addEventListener("change", onFilterChange);
    if (quarterFilter) quarterFilter.addEventListener("change", onFilterChange);
    if (sidebarSearch) sidebarSearch.addEventListener("input", renderSidebarDocuments);

    if (pdfFileInput) {
        pdfFileInput.addEventListener("change", () => {
            const file = pdfFileInput.files[0] || null;
            droppedPdfFile = file;
            updateSelectedFileUI(file);
            if (file) {
                setUploadStatus("", "");
            }
        });
    }

    const fileDropzone = document.getElementById("fileDropzone");
    if (fileDropzone && pdfFileInput) {
        ["dragenter", "dragover"].forEach((evtName) => {
            fileDropzone.addEventListener(evtName, (event) => {
                event.preventDefault();
                event.stopPropagation();
                fileDropzone.classList.add("drag-over");
            });
        });

        ["dragleave", "dragend"].forEach((evtName) => {
            fileDropzone.addEventListener(evtName, (event) => {
                event.preventDefault();
                event.stopPropagation();
                fileDropzone.classList.remove("drag-over");
            });
        });

        fileDropzone.addEventListener("drop", (event) => {
            event.preventDefault();
            event.stopPropagation();
            fileDropzone.classList.remove("drag-over");

            const file = event.dataTransfer?.files?.[0];
            if (!file) return;

            droppedPdfFile = file;
            try {
                const dt = new DataTransfer();
                dt.items.add(file);
                pdfFileInput.files = dt.files;
            } catch {
                // Fallback handled by droppedPdfFile
            }
            updateSelectedFileUI(file);
            setUploadStatus("", "");
        });
    }

    if (questionInput) {
        questionInput.addEventListener("input", () => {
            questionInput.style.height = "auto";
            questionInput.style.height = Math.min(questionInput.scrollHeight, 110) + "px";
        });

        questionInput.addEventListener("keydown", (event) => {
            if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                askQuestion();
            }
        });
    }

    if (toggleSidebarBtn) {
        toggleSidebarBtn.addEventListener("click", () => {
            document.getElementById("sidebar")?.classList.toggle("open");
            document.getElementById("copilotPanel")?.classList.remove("open");
        });
    }

    if (toggleCopilotBtn) {
        toggleCopilotBtn.addEventListener("click", () => {
            document.getElementById("copilotPanel")?.classList.toggle("open");
            document.getElementById("sidebar")?.classList.remove("open");
        });
    }
});
