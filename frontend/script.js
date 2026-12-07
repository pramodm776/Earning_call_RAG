
async function askQuestion() {

    const question = document.getElementById("question").value.trim();

    const answerBox = document.getElementById("answer");
    const status = document.getElementById("status");
    const button = document.getElementById("askButton");

    if (!question) {
        status.textContent = "Please enter a question.";
        return;
    }

    try {

        button.disabled = true;
        status.textContent = "Searching transcript and generating answer...";

        answerBox.innerHTML = "";

        // Send question to FastAPI
        const response = await fetch("/ask", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                question: question
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong");
        }

        // Display Gemini answer
        const answerTitle = document.createElement("h3");
        answerTitle.textContent = "AI Generated Answer";

        const answerContent = document.createElement("p");
        answerContent.textContent = data.answer;

        answerBox.appendChild(answerTitle);
        answerBox.appendChild(answerContent);

        // Display retrieved sources
        const sourceTitle = document.createElement("h3");
        sourceTitle.textContent = "Retrieved Sources";

        answerBox.appendChild(sourceTitle);

        if (data.sources && data.sources.length > 0) {

            data.sources.forEach((source, index) => {

                const sourceCard = document.createElement("div");
                sourceCard.className = "source-card";

                const heading = document.createElement("h4");
                heading.textContent = `Source ${index + 1} - Page ${source.page_number}`;

                const fileName = document.createElement("p");
                fileName.textContent = `File: ${source.source_file}`;

                const similarity = document.createElement("p");
                similarity.textContent =
                    `Similarity Score: ${source.similarity_score.toFixed(4)}`;

                const content = document.createElement("p");
                content.textContent = source.text;

                sourceCard.appendChild(heading);
                sourceCard.appendChild(fileName);
                sourceCard.appendChild(similarity);
                sourceCard.appendChild(content);

                answerBox.appendChild(sourceCard);

            });

        } else {

            const noSources = document.createElement("p");
            noSources.textContent = "No relevant sources found.";
            answerBox.appendChild(noSources);

        }

        status.textContent = "Answer and sources retrieved successfully!";

    } catch (error) {

        status.textContent = "Error: " + error.message;

    } finally {

        button.disabled = false;

    }
}
