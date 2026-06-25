# 🌱 FarmMate

**FarmMate** is a Python-based multi-agent system designed to assist farmers by combining expert crop disease diagnosis with real-time local weather observations. 

This repository serves as an educational demo of the **Model Context Protocol (MCP)** and **Agentic Design Patterns (ADK)**.

---

## 📋 Table of Contents
1. [The Problem & The Solution](#-the-problem--the-solution)
2. [Architecture Diagram](#-architecture-diagram)
3. [Dashboard Preview & Workflows](#%EF%B8%8F-dashboard-preview--workflows)
4. [How it Works: Key Concepts](#-how-it-works-key-concepts)
5. [File Structure](#-file-structure)
6. [Setup & Installation](#%EF%B8%8F-setup--installation)
7. [Running the Application](#-running-the-application)
8. [Camera Presentation Guide](#-camera-presentation-guide-for-the-user)

---

## 🔍 The Problem & The Solution

### The Problem
When a farmer identifies symptoms of a crop disease (e.g. brown leaf spots), they need two critical pieces of information to act effectively:
1. **Diagnosis**: What disease is this, and how is it treated?
2. **Context (Weather)**: Is it about to rain? Is it extremely windy? Is it scorching hot?

Applying treatment without checking the weather is wasteful and potentially harmful. For instance, spraying a liquid fungicide right before a heavy rain will wash the chemical away. Spraying botanical oils (like neem oil) during peak sun can burn plant foliage. 

### The Solution
**FarmMate** solves this with an orchestrator-agent framework:
- The **DiagnosisAgent** identifies the disease and suggests remedies based on local crop knowledge.
- The **WeatherAgent** dynamically retrieves real-time weather details.
- The **Orchestrator** combines both outputs to create **weather-aware action plans** (e.g., advising the farmer to delay spraying until a storm passes, or adjusting irrigation).

---

## 🏗️ Architecture Diagram

Here is how data flows through the system:

```text
       [ Farmer / Streamlit UI ]
                   │
                   ▼  (Submits crop problem & city)
            [ Orchestrator ]
             /            \
            / (Concurrent) \
           ▼                ▼
   [DiagnosisAgent]    [WeatherAgent]
     │                      │
     ├─► Reads Local        └─► Spawns MCP client stdio transport
     │   Knowledge File         │
     │   (farming_knowledge.md) └──► Connects to [Weather MCP Server]
     │                                     │
     └─► Calls Gemini API                  └─► Fetches Open-Meteo REST API
           (diagnose symptoms)                   (lat/lon & forecast)
           
                   │                        │
                   ▼                        ▼
           (Diagnosis Report)        (Weather Report)
            \                              /
             \                            /
              └──► [ Orchestrator ] ◄────┘
                         │
                         ├─► Synthesizes results using Gemini API
                         │
                         ▼
             [ Farmer / Streamlit UI ]
         (Displays Unified Action Plan)
```

---

## 🖼️ Dashboard Preview & Workflows
Below is a visual walk-through of the **FarmMate Pro** dashboard in action:

### 1. Interactive Demo Session
You can load symptom presets and cities with a single click to test different scenarios:
![Interactive Demo Session](images/demo.webp)

### 2. Live Weather Widget & Pathology Report
The system queries coordinates and fetches weather forecasts from Open-Meteo, displaying them in modern metric cards:
![Live Weather Context](images/metrics.png)

### 3. Synthesized Weather-Aware Spray Plan
The orchestrator combines pathology with live weather constraints, providing direct spray timelines and a download report button:
![Action Recommendation Plan](images/advice.png)

---

## 💡 How it Works: Key Concepts

### 1. Model Context Protocol (MCP)
**MCP** is an open standard that enables developers to build secure, modular integrations ("servers") that expose data and tools to AI models ("clients").
- In FarmMate, `weather_mcp.py` is the **MCP Server**. It exposes a tool called `get_weather`.
- `agents.py` contains the **MCP Client** code inside the `WeatherAgent`. It runs the server script as a subprocess, initializes the protocol, and calls the `get_weather` tool.

### 2. Agentic Patterns (ADK)
- **Specialized Agents**: Instead of asking a single prompt to do everything, we split roles. `DiagnosisAgent` specializes in crop disease, and `WeatherAgent` specializes in data gathering.
- **Orchestration**: The `Orchestrator` manages the lifecycle of the agents, executing tasks concurrently, and merging their outputs into a final synthesized recommendation.

---

## 📂 File Structure

- `skills/farming_knowledge.md` - Grounding reference data for crop symptoms and standard cures.
- `weather_mcp.py` - Custom weather MCP server using `FastMCP` wrapping Open-Meteo.
- `agents.py` - Core classes: `DiagnosisAgent`, `WeatherAgent`, and `Orchestrator`.
- `app.py` - Beautiful, easy-to-use Streamlit web interface.
- `.env.template` - Example configurations for environment variables.
- `requirements.txt` - Project python package dependencies.

---

## ⚙️ Setup & Installation

### 1. Prerequisites
- Python 3.10+
- Google Gemini API Key. You can get a free key from [Google AI Studio](https://aistudio.google.com/).

### 2. Set Up Virtual Environment & Install Dependencies
Clone the repository or navigate to the project directory, then run:

```bash
# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
source venv/bin/activate

# Install the required packages
pip install -r requirements.txt
```

### 3. Environment Variables
Create a `.env` file in the root directory by copying the template:

```bash
cp .env.template .env
```

Open the `.env` file and replace `your_gemini_api_key_here` with your actual Google Gemini API key:
```env
GEMINI_API_KEY=AIzaSy...
```

---

## 🚀 Running the Application

Ensure your virtual environment is active, then launch the Streamlit server:

```bash
streamlit run app.py
```

1. Open your browser to the URL displayed in the terminal (usually `http://localhost:8501`).
2. Input a crop problem (e.g. *"My potato plant leaves are showing dark spots and look water-soaked"*).
3. Input your city (e.g. *"Seattle"* or *"Nairobi"*).
4. Click **Get FarmMate Advice** and view the agent collaboration in action!

---

## 🎥 Camera Presentation Guide (For the User)

Preparing to explain this on camera? Here are the three key points explained in plain English:

### 1. What the MCP server is doing
The **MCP server** acts like a standardized translator. Instead of writing API integration code directly inside our AI prompts, the MCP server hosts a modular tool (`get_weather`) that fetches data from the web. The AI (via the MCP Client) connects to this server through a standard pipe (standard input/output), asking for weather details without needing to know *how* the API works. It turns external data into standard "skills" the AI can use.

### 2. How the two agents communicate
In this system, the agents don't talk directly to each other; they are coordinated by an **Orchestrator** (the hub-and-spoke model).
1. The Orchestrator kicks off both agents at the same time.
2. The **Diagnosis Agent** uses Gemini to read the crop symptoms and compare them against our local knowledge file (`farming_knowledge.md`).
3. The **Weather Agent** queries the Weather MCP server to get the local temperature and rainfall.
4. The Orchestrator gathers both reports and hands them to Gemini a second time, asking: *"Given this disease and this weather, what is the exact step-by-step action plan?"*

### 3. Where security is handled
Security is handled at two main checkpoints:
- **API Key Containment**: The Gemini API key is loaded into local memory from the `.env` file at runtime. It is never coded into the repository or shared with the MCP server.
- **Process Isolation**: The MCP server runs as a separate, sandboxed subprocess. It has no access to the LLM agent's credentials or broader state. The client only communicates with it via standard I/O (stdin/stdout), meaning the server cannot make unauthorized changes to the client's host system.
