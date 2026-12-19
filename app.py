
from flask import Flask, render_template, request, jsonify, make_response, send_file
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import pandas as pd
import os
import io
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from dotenv import load_dotenv
from google import genai

load_dotenv()

app = Flask(__name__)

app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# Gemini AI connection
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Dataset upload and analysis
@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file selected"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "Please select a file"}), 400

    try:
        if file.filename.lower().endswith(".csv"):
            df = pd.read_csv(file)
        elif file.filename.lower().endswith(".xlsx"):
            df = pd.read_excel(file)
        else:
            return jsonify({"error": "Upload CSV or Excel files only"}), 400

        if df.empty:
            return jsonify({"error": "Dataset is empty"}), 400

        numeric_columns = df.select_dtypes(include="number").columns
        chart_url = None

        if len(numeric_columns) > 0:
            chart_column = (
                "Marks" if "Marks" in df.columns
                else numeric_columns[0]
            )

            plt.figure(figsize=(8, 5))
            plt.hist(df[chart_column].dropna(), bins=10, edgecolor="black")
            plt.title(f"{chart_column} Distribution")
            plt.xlabel(chart_column)
            plt.ylabel("Number of Records")
            plt.tight_layout()

            plt.savefig("static/dataset_chart.png")
            plt.close()

            chart_url = "/static/dataset_chart.png"

        result = {
            "filename": file.filename,
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "column_names": df.columns.tolist(),
            "column_details": [
                {
                    "name": str(col),
                    "data_type": str(df[col].dtype),
                    "missing": int(df[col].isnull().sum())
                }
                for col in df.columns
            ],
            "numeric_summary": df.describe().round(2).to_dict(),
            "missing_values": int(df.isnull().sum().sum()),
            "duplicates": int(df.duplicated().sum()),
            "preview": df.head(5).fillna("").to_dict(orient="records"),
            "chart_url": chart_url
        }

        if client:
            try:
                dataset_summary = df.describe(include="all").to_string()

                prompt = f"""
                You are DataSmart AI, a data analytics expert.
                Analyse this dataset and explain:
                1. Important patterns.
                2. Highest and lowest values.
                3. Interesting observations.
                4. Suggestions for improvement.

                Dataset summary:
                {dataset_summary}

                Explain in simple language for students.
                """

                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )

                result["ai_insights"] = response.text or "No insights generated."

            except Exception as e:
                print("AI insights error:", e)
                result["ai_insights"] = "AI insights are temporarily unavailable."
        else:
            result["ai_insights"] = "Gemini API key is not configured."

        return jsonify(result)

    except Exception as e:
        print("Upload error:", e)
        return jsonify({"error": "Unable to read this dataset"}), 400


# Download analysis report
@app.route("/download-report", methods=["POST"])
def download_report():
    data = request.get_json()

    if not data:
        return jsonify({"error": "No report data received"}), 400

    report = pd.DataFrame({
        "Metric": [
            "File Name",
            "Total Rows",
            "Total Columns",
            "Missing Values",
            "Duplicate Rows"
        ],
        "Value": [
            data.get("filename", ""),
            data.get("rows", 0),
            data.get("columns", 0),
            data.get("missing_values", 0),
            data.get("duplicates", 0)
        ]
    })

    output = io.StringIO()
    report.to_csv(output, index=False)

    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = (
        "attachment; filename=DataSmart_AI_Report.csv"
    )
    response.headers["Content-Type"] = "text/csv"

    return response

# Download PDF Analysis Report
@app.route("/download-pdf", methods=["POST"])
def download_pdf():
    data = request.get_json(silent=True) or {}

    if not data:
        return jsonify({"error": "No report data received"}), 400

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4
    y = height - 60

    pdf.setFillColor(colors.HexColor("#111827"))
    pdf.rect(0, 0, width, height, fill=1, stroke=0)

    pdf.setFillColor(colors.HexColor("#38bdf8"))
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(50, y, "DataSmart AI Report")

    y -= 45
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica", 12)

    details = [
        f"Dataset: {data.get('filename', 'Unknown')}",
        f"Total Rows: {data.get('rows', 0)}",
        f"Total Columns: {data.get('columns', 0)}",
        f"Missing Values: {data.get('missing_values', 0)}",
        f"Duplicate Rows: {data.get('duplicates', 0)}"
    ]

    for item in details:
        pdf.drawString(50, y, item)
        y -= 30

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(50, 40, "Generated by DataSmart AI")

    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="DataSmart_AI_Report.pdf",
        mimetype="application/pdf"
    )
# Gemini AI chatbot
@app.route("/chat", methods=["POST"])
def chat():
    if not client:
        return jsonify({"reply": "Gemini API key is missing."}), 500

    data = request.get_json(silent=True) or {}
    question = data.get("message", "").strip()

    if not question:
        return jsonify({"reply": "Please enter a question."}), 400

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=(
                "You are DataSmart AI, a helpful data analytics assistant. "
                "Explain answers simply with examples.\n\n" + question
            )
        )

        return jsonify({
            "reply": response.text or "No response generated."
        })

    except Exception as e:
        print("Gemini error:", e)
        return jsonify({
            "reply": "Sorry, AI is temporarily unavailable. Please try again."
        }), 500


# Data cleaning
@app.route("/clean-dataset", methods=["POST"])
def clean_dataset():
    if "file" not in request.files:
        return jsonify({"error": "Please upload a dataset"}), 400

    file = request.files["file"]

    try:
        if file.filename.lower().endswith(".csv"):
            df = pd.read_csv(file)
        elif file.filename.lower().endswith(".xlsx"):
            df = pd.read_excel(file)
        else:
            return jsonify({"error": "Upload CSV or Excel files only"}), 400

        if request.form.get("remove_duplicates") == "true":
            df = df.drop_duplicates()

        method = request.form.get("missing_method", "none")

        if method == "drop":
            df = df.dropna()

        elif method == "mean":
            numeric_columns = df.select_dtypes(include="number").columns
            df[numeric_columns] = df[numeric_columns].fillna(
                df[numeric_columns].mean()
            )

        output = df.to_csv(index=False)

        response = make_response(output)
        response.headers["Content-Disposition"] = (
            "attachment; filename=DataSmart_AI_Cleaned.csv"
        )
        response.headers["Content-Type"] = "text/csv"

        return response

    except Exception as e:
        print("Cleaning error:", e)
        return jsonify({"error": "Unable to clean this dataset"}), 400


# Generate selected chart
@app.route("/generate-chart", methods=["POST"])
def generate_chart():
    if "file" not in request.files:
        return jsonify({"error": "Please upload a dataset"}), 400

    file = request.files["file"]
    chart_type = request.form.get("chart_type", "bar")

    try:
        if file.filename.lower().endswith(".csv"):
            df = pd.read_csv(file)
        elif file.filename.lower().endswith(".xlsx"):
            df = pd.read_excel(file)
        else:
            return jsonify({"error": "Upload CSV or Excel files only"}), 400

        numeric_columns = df.select_dtypes(include="number").columns

        if len(numeric_columns) == 0:
            return jsonify({"error": "No numeric columns found"}), 400

        column = numeric_columns[0]
        values = df[column].dropna()

        if values.empty:
            return jsonify({"error": "No numeric data available"}), 400

        plt.figure(figsize=(8, 5), facecolor="#111827")
        ax = plt.gca()
        ax.set_facecolor("#1f2937")
        ax.tick_params(colors="white")
        ax.xaxis.label.set_color("white")
        ax.yaxis.label.set_color("white")
        ax.title.set_color("white")

        for spine in ax.spines.values():
            spine.set_color("#64748b")

        if chart_type == "bar":
            plt.bar(
                values.index.astype(str),
                values,
                color="#38bdf8",
                edgecolor="white"
            )
            plt.xlabel("Records")
            plt.ylabel(column)
            plt.title("Bar Chart")

        elif chart_type == "pie":
            values = values.head(8)

            if (values < 0).any() or values.sum() <= 0:
                plt.close()
                return jsonify({
                    "error": "Pie chart needs positive values"
                }), 400

            plt.pie(
                values,
                labels=values.index.astype(str),
                autopct="%1.1f%%",
                colors=[
                    "#38bdf8", "#818cf8", "#34d399",
                    "#fbbf24", "#f472b6", "#fb7185",
                    "#a78bfa", "#2dd4bf"
                ],
                textprops={"color": "white"},
                wedgeprops={
                    "edgecolor": "#111827",
                    "linewidth": 2
                }
            )
            plt.title("Pie Chart", color="white")

        elif chart_type == "line":
            plt.plot(
                values.index,
                values,
                marker="o",
                color="#38bdf8",
                linewidth=2
            )
            plt.xlabel("Records")
            plt.ylabel(column)
            plt.title("Line Chart")

        elif chart_type == "histogram":
            plt.hist(
                values,
                bins=10,
                color="#818cf8",
                edgecolor="white"
            )
            plt.xlabel(column)
            plt.ylabel("Frequency")
            plt.title("Histogram")

        else:
            plt.close()
            return jsonify({"error": "Invalid chart type"}), 400

        plt.tight_layout()

        image_data = io.BytesIO()
        plt.savefig(image_data, format="png")
        plt.close()
        image_data.seek(0)

        return send_file(image_data, mimetype="image/png")

    except Exception as e:
        plt.close()
        print("Chart error:", e)
        return jsonify({"error": "Unable to generate chart"}), 400
if __name__ == "__main__":
    app.run(debug=True)