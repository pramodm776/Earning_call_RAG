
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
        answerBox.textContent = "";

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
        answerBox.textContent = data.answer;

        status.textContent = "Answer generated successfully!";

    } catch (error) {

        status.textContent = "Error: " + error.message;

    } finally {

        button.disabled = false;

    }
}
