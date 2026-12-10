

async function loadDocuments() {

    const companyFilter = document.getElementById("companyFilter");
    const quarterFilter = document.getElementById("quarterFilter");
    const status = document.getElementById("status");

    try {
        const response = await fetch("/documents");
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to load documents");
        }

        const documents = data.documents || [];

        const companies = [
            ...new Set(
                documents
                    .map(doc => doc.company)
                    .filter(value => value && value !== "Not specified")
            )
        ];

        const quarters = [
            ...new Set(
                documents
                    .map(doc => doc.quarter)
                    .filter(value => value && value !== "Not specified")
            )
        ];

        companyFilter.innerHTML =
            '<option value="">All Companies</option>';

        quarterFilter.innerHTML =
            '<option value="">All Quarters</option>';

        companies.forEach(company => {
            const option = document.createElement("option");
            option.value = company;
            option.textContent = company;
            companyFilter.appendChild(option);
        });

        quarters.forEach(quarter => {
            const option = document.createElement("option");
            option.value = quarter;
            option.textContent = quarter;
            quarterFilter.appendChild(option);
        });

        status.textContent = "Company and quarter filters loaded!";

    } catch (error) {
        status.textContent = "Error: " + error.message;
    }
}


async function uploadDocument() {

    const fileInput = document.getElementById("pdfFile");
    const companyInput = document.getElementById("company");
    const quarterInput = document.getElementById("quarter");

    const uploadButton = document.getElementById("uploadButton");
    const uploadStatus = document.getElementById("uploadStatus");

    const file = fileInput.files[0];
    const company = companyInput.value.trim();
    const quarter = quarterInput.value.trim();

    if (!file) {
        uploadStatus.textContent = "Please select a PDF file.";
        return;
    }

    if (!company || !quarter) {
        uploadStatus.textContent = "Please enter company and quarter.";
        return;
    }

    if (!file.name.toLowerCase().endsWith(".pdf")) {
        uploadStatus.textContent = "Only PDF files are allowed.";
        return;
    }

    try {
        uploadButton.disabled = true;
        uploadStatus.textContent = "Uploading and processing PDF...";

        const formData = new FormData();

        formData.append("file", file);
        formData.append("company", company);
        formData.append("quarter", quarter);

        const response = await fetch("/upload", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Upload failed");
        }

        uploadStatus.textContent =
            `${data.filename} uploaded and indexed successfully!`;

        await loadDocuments();

        fileInput.value = "";
        companyInput.value = "";
        quarterInput.value = "";

    } catch (error) {
        uploadStatus.textContent = "Error: " + error.message;

    } finally {
        uploadButton.disabled = false;
    }
}


async function askQuestion() {

    const question = document.getElementById("question").value.trim();

    const company = document.getElementById("companyFilter").value;
    const quarter = document.getElementById("quarterFilter").value;

    const answerBox = document.getElementById("answer");
    const status = document.getElementById("status");
    const button = document.getElementById("askButton");

    if (!question) {
        status.textContent = "Please enter a question.";
        return;
    }

    try {
        button.disabled = true;
        status.textContent = "Searching documents and generating answer...";

        answerBox.innerHTML = "";

        const response = await fetch("/ask", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question: question,
                company: company || null,
                quarter: quarter || null
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong");
        }

        const answerTitle = document.createElement("h3");
        answerTitle.textContent = "AI Generated Answer";

        const answerContent = document.createElement("p");
        answerContent.textContent = data.answer;

        answerBox.appendChild(answerTitle);
        answerBox.appendChild(answerContent);

        const sourceTitle = document.createElement("h3");
        sourceTitle.textContent = "Retrieved Sources";

        answerBox.appendChild(sourceTitle);

        if (data.sources && data.sources.length > 0) {

            data.sources.forEach((source, index) => {

                const sourceCard = document.createElement("div");
                sourceCard.className = "source-card";

                const heading = document.createElement("h4");
                heading.textContent =
                    `Source ${index + 1} - ${source.company} - ${source.quarter}`;

                const page = document.createElement("p");
                page.textContent = `Page: ${source.page_number}`;

                const similarity = document.createElement("p");
                similarity.textContent =
                    `Similarity Score: ${Number(source.similarity_score).toFixed(4)}`;

                const content = document.createElement("p");
                content.textContent = source.text;

                sourceCard.appendChild(heading);
                sourceCard.appendChild(page);
                sourceCard.appendChild(similarity);
                sourceCard.appendChild(content);

                answerBox.appendChild(sourceCard);
            });

        } else {
            const noSources = document.createElement("p");
            noSources.textContent = "No relevant sources found.";
            answerBox.appendChild(noSources);
        }

        status.textContent = "Answer generated successfully!";

    } catch (error) {
        status.textContent = "Error: " + error.message;

    } finally {
        button.disabled = false;
    }
}


document.addEventListener("DOMContentLoaded", loadDocuments);
