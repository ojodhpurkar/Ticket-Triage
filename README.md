# Ticket Triage Prototype (Promptathon 2026)

This is a working prototype for the "AI-Powered Service Ticket Triage" use case. It uses Google Gemini 1.5 Flash to automatically classify, prioritise, and route field service requests from raw text.

## Prerequisites
1. Python 3.9+
2. A free Google Gemini API Key from [Google AI Studio](https://aistudio.google.com/)

## How to Run Locally

1. **Install dependencies:**
   Open your terminal in this directory (`ticket_triage_demo`) and run:
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the Streamlit App:**
   Run the following command:
   ```bash
   streamlit run app.py
   ```

3. **Use the App:**
   - The app will open in your browser automatically (usually at `http://localhost:8501`).
   - Paste your Gemini API Key into the sidebar.
   - You can use the default text or paste a sample HVAC service ticket.
   - Click "Triage Ticket" and instantly view the classification, routing, and priority insights.
