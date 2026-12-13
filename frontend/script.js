
// ==========================================
// 1. LOAD COMPANY AND QUARTER FILTERS
// ==========================================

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

        // Reset company dropdown
        companyFilter.innerHTML = "";

        const allCompanies = document.createElement("option");
        allCompanies.value = "";
        allCompanies.textContent = "All Companies";
        companyFilter.appendChild(allCompanies);

        companies.forEach(company => {

            const option = document.createElement("option");

            option.value = company;
            option.textContent = company;

            companyFilter.appendChild(option);

        });


        // Reset quarter dropdown
        quarterFilter.innerHTML = "";

        const allQuarters = document.createElement("option");
        allQuarters.value = "";
        allQuarters.textContent = "All Quarters";
        quarterFilter.appendChild(allQuarters);

        quarters.forEach(quarter => {

            const option = document.createElement("option");

            option.value = quarter;
            option.textContent = quarter;

            quarterFilter.appendChild(option);

        });

        status.textContent = `${documents.length} indexed documents loaded.`;

    }

    catch (error) {

        status.textContent = "Error loading documents: " + error.message;

    }

}


// ==========================================
// 2. UPLOAD AND PROCESS PDF
// ==========================================

async function uploadDocument() {

    const fileInput = document.getElementById("pdfFile");
    const companyInput = document.getElementById("company");
    const quarterInput = document.getElementById("quarter");

    const uploadButton = document.getElementById("uploadButton");
    const uploadStatus = document.getElementById("uploadStatus");

    const file = fileInput.files[0];

    const company = companyInput.value.trim();
    const quarter = quarterInput.value.trim();


    // Validate inputs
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

        uploadStatus.textContent =
            "Uploading PDF and generating embeddings... Please wait.";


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
            `${data.filename} uploaded and indexed successfully! ` +
            `Chunks: ${data.total_chunks}`;


        // Refresh filters after successful upload
        await loadDocuments();


        // Clear upload fields
        fileInput.value = "";
        companyInput.value = "";
        quarterInput.value = "";

    }

    catch (error) {

        uploadStatus.textContent = "Upload error: " + error.message;

    }

    finally {

        uploadButton.disabled = false;

    }

}


// ==========================================
// 3. ASK QUESTION AND GENERATE ANSWER
// ==========================================

async function askQuestion() {

    const question = document.getElementById("question").value.trim();

    const company = document.getElementById("companyFilter").value;
    const quarter = document.getElementById("quarterFilter").value;

    const answerBox = document.getElementById("answer");
    const status = document.getElementById("status");
    const askButton = document.getElementById("askButton");


    // Validate question
    if (!question) {

        status.textContent = "Please enter a question.";
        return;

    }


    try {

        askButton.disabled = true;

        status.textContent =
            "Searching transcripts and generating answer...";

        answerBox.textContent = "Please wait...";


        // Send question and filters to FastAPI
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

            const errorMessage =
                typeof data.detail === "string"
                    ? data.detail
                    : JSON.stringify(data.detail || data);

            throw new Error(errorMessage || "Unable to generate answer");
        }


        // Display generated answer
        answerBox.innerHTML = "";

        const answerText = document.createElement("p");
        answerText.textContent = data.answer;

        answerBox.appendChild(answerText);


        // Display source citations
        const sources = data.sources || [];

        if (sources.length > 0) {

            const sourceHeading = document.createElement("h3");

            sourceHeading.textContent = "Sources";

            answerBox.appendChild(sourceHeading);


            sources.forEach((source, index) => {

                const sourceCard = document.createElement("div");

                sourceCard.className = "source-card";


                const sourceTitle = document.createElement("h4");

                sourceTitle.textContent = `Source ${index + 1}`;

                sourceCard.appendChild(sourceTitle);


                const details = document.createElement("p");

                details.textContent =
                    `Company: ${source.company || "Unknown"} | ` +
                    `Quarter: ${source.quarter || "Unknown"} | ` +
                    `Page: ${source.page_number ?? "Unknown"}`;

                sourceCard.appendChild(details);


                if (source.similarity_score !== undefined) {

                    const score = document.createElement("p");

                    score.textContent =
                        `Similarity: ${Number(source.similarity_score).toFixed(4)}`;

                    sourceCard.appendChild(score);

                }


                if (source.text) {

                    const excerpt = document.createElement("p");

                    excerpt.textContent = source.text;

                    sourceCard.appendChild(excerpt);

                }


                answerBox.appendChild(sourceCard);

            });

        }

        else {

            const noSources = document.createElement("p");

            noSources.textContent = "No source citations were returned.";

            answerBox.appendChild(noSources);

        }


        status.textContent = "Answer generated successfully!";

    }

    catch (error) {

        answerBox.textContent = "Unable to generate answer.";

        status.textContent = "Error: " + error.message;

    }

    finally {

        askButton.disabled = false;

    }

}


// ==========================================
// 4. INITIALIZE APPLICATION
// ==========================================

document.addEventListener("DOMContentLoaded", () => {

    loadDocuments();

});
