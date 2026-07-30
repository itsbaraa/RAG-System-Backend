# RAG System Backend

This repository contains the backend implementation for a Retrieval-Augmented Generation (RAG) system, as well as the database connection and APIs.

## System Diagram

<img width="1216" height="636" alt="image" src="https://github.com/user-attachments/assets/bf2a41d3-9807-43aa-8924-12eab9efd991" />


## Overview

This RAG system is designed to provide answers to user queries by leveraging a knowledge base. It uses a pipeline that involves retrieving relevant documents and then generating a response based on those documents.

## Features

* **Automated Data Collection**: Web scraping script to build a comprehensive knowledge base.
* **Data Indexing**: A script to index the collected data into a Vector Database, to ensure quick responses.
* **Chat API**: An API endpoint provides an interface to interact with the Retrieval-Augmented Generation (RAG) pipeline.
* **Intelligent RAG System**: The RAG system intelligently queries the vector database based on user questions. It retrieves only the most relevant information to be processed by the Gemini LLM for accurate, context-aware answers.

## Getting Started

### Prerequisites

*   Docker and Docker Compose
*   Python 3.8+

### Installation and Deploying
  
**1. Clone the Repository**
```bash
git clone https://github.com/SmartMethodCoop/Backend.git
cd Backend
```

**2. Install Dependencies**
```bash
pip install -r requirements.txt
```

**3. Configure Environment**

Copy the example `.env.example` file to a new `.env` file and add your Gemini API key.

**4. Run the Database**
```bash
docker compose up -d
```

**5. Populate the Database**

First, run the scraping script to gather data. 
> **Note:** You may need to update the output file path for `transactions.json` in the script.

Next, run the indexing script to load the scraped data into the vector database.
> **Note:** Ensure the script points to the correct `transactions.json` file path.

**6. Start the API**
```bash
uvicorn app.main:app --port 5000
```
The API will be accessible at `http://localhost:5000`
  
You can test the `/chat` endpoint at `http://localhost:5000/docs`.
