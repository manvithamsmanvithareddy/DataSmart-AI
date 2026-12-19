
async function uploadDataset() {
    const fileInput = document.getElementById("dataset-file");
    const result = document.getElementById("analysis-result");

    if (!fileInput.files.length) {
        alert("Please select a CSV or Excel file!");
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    result.innerHTML = "Analysing your dataset...";

    try {
        const response = await fetch("/upload", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Upload failed");
        }

        result.innerHTML = `
            <h3>Analysis Results</h3>

            <button type="button" id="download-report-btn">
                📥 Download Analysis Report
            </button>
            <button id="download-pdf-btn" type="button">
    📄 Download PDF Report
</button>

            <h3>AI-Powered Dataset Insights</h3>

            <div class="ai-insights">
                ${data.ai_insights
                    ? data.ai_insights.replace(/\n/g, "<br>")
                    : "AI insights are not available."}
            </div>

            <div class="live-stats">
                <div class="live-stat-card">
                    <h3>📁 File Name</h3>
                    <p>${data.filename}</p>
                </div>

                <div class="live-stat-card">
                    <h3>📊 Total Rows</h3>
                    <p>${data.rows}</p>
                </div>

                <div class="live-stat-card">
                    <h3>📋 Total Columns</h3>
                    <p>${data.columns}</p>
                </div>

                <div class="live-stat-card">
                    <h3>⚠️ Missing Values</h3>
                    <p>${data.missing_values}</p>
                </div>

                <div class="live-stat-card">
                    <h3>🔄 Duplicate Rows</h3>
                    <p>${data.duplicates}</p>
                </div>
            </div>

            ${data.chart_url ? `
                <h3>Marks Distribution Chart</h3>
                <img src="${data.chart_url}?t=${Date.now()}"
                     alt="Dataset Distribution Chart"
                     style="width:100%; max-width:600px;">
            ` : "<p>No numeric columns available for chart.</p>"}

            <h3>🔍 Data Quality Report</h3>

            <div class="quality-report">
                <p>
                    ${data.missing_values === 0
                        ? "✅ No missing values found."
                        : "⚠️ Missing values detected: " + data.missing_values}
                </p>

                <p>
                    ${data.duplicates === 0
                        ? "✅ No duplicate records found."
                        : "⚠️ Duplicate records detected: " + data.duplicates}
                </p>

                <p>
                    ${data.missing_values === 0 && data.duplicates === 0
                        ? "🎉 Your dataset passed these basic quality checks!"
                        : "💡 Consider cleaning your dataset before further analysis."}
                </p>
            </div>

            <h3>📋 Dataset Column Information</h3>

            <table class="column-table">
                <thead>
                    <tr>
                        <th>Column Name</th>
                        <th>Data Type</th>
                        <th>Missing Values</th>
                    </tr>
                </thead>

                <tbody>
                    ${data.column_details.map(col => `
                        <tr>
                            <td>${col.name}</td>
                            <td>${col.data_type}</td>
                            <td>${col.missing}</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>

            <h3>📈 Statistical Summary</h3>

            <div class="summary-table-container">
                <table class="summary-table">
                    <thead>
                        <tr>
                            <th>Statistic</th>
                            ${Object.keys(data.numeric_summary).map(col =>
                                `<th>${col}</th>`
                            ).join("")}
                        </tr>
                    </thead>

                    <tbody>
                        ${["count", "mean", "std", "min", "25%", "50%", "75%", "max"].map(stat => `
                            <tr>
                                <td>${stat}</td>
                                ${Object.keys(data.numeric_summary).map(col =>
                                    `<td>${data.numeric_summary[col][stat] ?? "-"}</td>`
                                ).join("")}
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>

            <h3>Dataset Preview (First 5 Rows)</h3>

            <table border="1" cellpadding="10" cellspacing="0">
                <thead>
                    <tr>
                        ${data.column_names.map(col =>
                            `<th>${col}</th>`
                        ).join("")}
                    </tr>
                </thead>

                <tbody>
                    ${data.preview.map(row => `
                        <tr>
                            ${data.column_names.map(col =>
                                `<td>${row[col] ?? ""}</td>`
                            ).join("")}
                        </tr>
                    `).join("")}
                </tbody>
            </table>

            <h4>Column Names</h4>
            <p>${data.column_names.join(", ")}</p>
        `;

        // Download report button
        const downloadBtn = document.getElementById("download-report-btn");

        downloadBtn.addEventListener("click", async () => {
            try {
                const reportResponse = await fetch("/download-report", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(data)
                });

                if (!reportResponse.ok) {
                    throw new Error("Report download failed");
                }

                const blob = await reportResponse.blob();
                const url = URL.createObjectURL(blob);

                const link = document.createElement("a");
                link.href = url;
                link.download = "DataSmart_AI_Report.csv";

                document.body.appendChild(link);
                link.click();
                link.remove();

                URL.revokeObjectURL(url);

            } catch (error) {
                alert(error.message);
            }
        });
        // Download PDF report button
        const pdfBtn = document.getElementById("download-pdf-btn");

        pdfBtn.addEventListener("click", async () => {
            try {
                const response = await fetch("/download-pdf", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(data)
                });

                if (!response.ok) {
                    throw new Error("PDF download failed");
                }

                const blob = await response.blob();
                const url = URL.createObjectURL(blob);

                const link = document.createElement("a");
                link.href = url;
                link.download = "DataSmart_AI_Report.pdf";

                document.body.appendChild(link);
                link.click();
                link.remove();

                URL.revokeObjectURL(url);

            } catch (error) {
                alert(error.message);
            }
        });

    } catch (error) {
        result.textContent = error.message;
    }
}


// DataSmart AI Chatbot
async function sendMessage() {
    const input = document.getElementById("chat-message");
    const chatBox = document.getElementById("chat-box");

    const message = input.value.trim();

    if (!message) {
        alert("Please enter a question!");
        return;
    }

    const userMessage = document.createElement("div");
    userMessage.className = "user-message";
    userMessage.textContent = "You: " + message;
    chatBox.appendChild(userMessage);

    input.value = "";

    const loading = document.createElement("div");
    loading.className = "bot-message";
    loading.textContent = "DataSmart AI is thinking...";
    chatBox.appendChild(loading);

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.reply || "Chat request failed");
        }

        loading.textContent = "DataSmart AI: " + data.reply;

    } catch (error) {
        loading.textContent = "Error: " + error.message;
    }
}async function cleanDataset() {
    const fileInput = document.getElementById("dataset-file");
    const removeDuplicates = document.getElementById("remove-duplicates").checked;
    const missingMethod = document.getElementById("missing-method").value;
    const result = document.getElementById("cleaning-result");

    if (!fileInput.files.length) {
        result.innerHTML = "<p>Please upload a dataset first.</p>";
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    formData.append("remove_duplicates", removeDuplicates);
    formData.append("missing_method", missingMethod);

    result.innerHTML = "<p>Cleaning your dataset...</p>";

    try {
        const response = await fetch("/clean-dataset", {
            method: "POST",
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || "Cleaning failed");
        }

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");
        link.href = url;
        link.download = "DataSmart_AI_Cleaned.csv";
        link.click();

        URL.revokeObjectURL(url);

        result.innerHTML = "<p>Dataset cleaned successfully! Your cleaned CSV has been downloaded.</p>";

    } catch (error) {
        result.innerHTML = "<p>Error: " + error.message + "</p>";
    }
}async function generateSelectedChart() {
    const fileInput = document.getElementById("dataset-file");
    const chartType = document.getElementById("chart-type").value;
    const result = document.getElementById("custom-chart-result");

    if (!fileInput.files.length) {
        result.innerHTML = "<p>Please upload a dataset first.</p>";
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    formData.append("chart_type", chartType);

    result.innerHTML = "<p>Generating chart...</p>";

    try {
        const response = await fetch("/generate-chart", {
            method: "POST",
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || "Chart generation failed");
        }

        const blob = await response.blob();
        const imageUrl = URL.createObjectURL(blob);

        result.innerHTML = `
            <h3>Your ${chartType} Chart</h3>
            <img src="${imageUrl}" alt="${chartType} chart"
                 style="max-width:100%; border-radius:10px;">
        `;

    } catch (error) {
        result.innerHTML = "<p>Error: " + error.message + "</p>";
    }
}