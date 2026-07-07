# Fluid AI - Autonomous AI Document Generator Agent

An autonomous AI agent system built in Python using FastAPI. It accepts a user's natural language request, drafts an execution plan (TODO list), generates detailed content sections, reflects/reviews the draft (with revision fallback), and compiles a beautifully styled Microsoft Word (`.docx`) report.

---

## 🛠️ Architecture and Agent Workflow

```mermaid
graph TD
    A[User Prompt /agent] --> B[Planner Agent]
    B -->|Determine Doc Type, Assumptions, Task Checklist| C[Executor Agent]
    C -->|Draft Content Sections| D[Reviewer Agent]
    D -->|Self-Check & Score| E{Approved?}
    E -->|No: Retry Loop max 2| F[Executor Agent Revision]
    F --> D
    E -->|Yes / Max Retries reached| G[Docx Generator Service]
    G -->|Parse Markdown and Style Docx| H[Final Styled Word Document]
```

### 1. **Planner Agent** ([planner.py](file:///d:/Fluid%20AI/app/agents/planner.py))
Analyzes the prompt, determines the document type, notes assumptions (resolving ambiguity), and designs a 3-6 task plan.

### 2. **Executor Agent** ([executor.py](file:///d:/Fluid%20AI/app/agents/executor.py))
Executes the tasks sequentially. It feeds previous section content back into the LLM context to maintain writing coherence and transitions.

### 3. **Reviewer Agent (Reflection / Self-Check)** ([reviewer.py](file:///d:/Fluid%20AI/app/agents/reviewer.py))
*Mandatory Engineering Improvement.* Refuses the draft if it contains square-bracketed placeholders (e.g. `[Date]`), lacks detail, or has a mismatched tone. If rejected, it returns specific revision feedback.

### 4. **Docx Generator Service** ([docx_generator.py](file:///d:/Fluid%20AI/app/services/docx_generator.py))
Builds the Word document using custom typography (Calibri/Arial), page margins (1.0 inch), page breaks, formatted lists, styled headers (keep-with-next to avoid orphan headers), and colored tables (alternating row backgrounds, custom padding).

---

## 🌟 Real Engineering Improvement: Reflection/Self-Check

We chose **Reflection/Self-Check** because generative LLMs frequently output placeholders (e.g., `[Insert Client Name]`) or fail to maintain style uniformity.
* **How it works:** After drafting, the Reviewer assesses the full document. If quality is low or placeholders are present, it gives actionable feedback and triggers a revision loop (maximum 2 retries).
* **Benefit:** It guarantees that the client receives a document that is ready to use and doesn't contain awkward AI template indicators.

---

## 🚀 Setup & Execution Instructions

### Prerequisites
* Python 3.9+
* A Gemini API key (free tier).

### 1. Installation
Install dependencies in your local environment:
```bash
pip install -r requirements.txt
```

### 2. Configuration
Open [.env](file:///d:/Fluid%20AI/.env) and insert your Gemini API Key:
```env
GEMINI_API_KEY=your_actual_api_key_here
```

### 3. Running the Server
Run the application from the root directory:
```bash
python main.py
```
The server will start at `http://127.0.0.1:8000`.

---

## 🧪 Testing the API

### Test Case 1: Standard Business Request
Send a POST request with the content of `demo/request1.json` to generate a Chatbot proposal:
```bash
curl -X POST http://127.0.0.1:8000/agent \
  -H "Content-Type: application/json" \
  -d @demo/request1.json
```

### Test Case 2: Ambiguous Request (Forces Assumptions)
Send the content of `demo/request2.json` to generate a launch plan using assumptions:
```bash
curl -X POST http://127.0.0.1:8000/agent \
  -H "Content-Type: application/json" \
  -d @demo/request2.json
```

---

## ⚖️ Engineering Tradeoffs

1. **Simplicity vs. Extensibility:** We chose direct HTTP calls for LLM integration over large orchestrators (like LangChain or CrewAI). This minimizes dependency bloat and makes the codebase simple, fast to debug, and easily adaptable to different LLM endpoints.
2. **Deterministic Layouts vs. Flex Formatting:** Instead of translating arbitrary HTML to Docx, we built a light custom Markdown parser in python-docx. This guarantees that tables, headers, and bullet points are rendered with a strict corporate theme, prioritizing visual elegance over free-form flexibility.
