# Quick Start Guide - Dobby AI Assistant

## 🚀 Get Started in 5 Minutes

### 1. Prerequisites
- Node.js 16+ installed
- Python 3.8+ installed
- pip (Python package manager)

### 2. Installation

```bash
# Clone the repository
git clone https://github.com/getmanele/Dobby-v01.git
cd Dobby-v01

# Install Node.js dependencies
npm install

# Install Python dependencies
pip3 install -r python/requirements.txt

# Optional: For full AI features (neural network embeddings)
pip3 install torch transformers sentence-transformers
```

### 3. Run

```bash
# Start the server
npm start

# Or use the start script
./start.sh
```

### 4. Use

Open your browser and go to: **http://localhost:3000**

## 💡 Usage Examples

### Tell Dobby to Remember Things
- "Remember that I prefer Python for machine learning"
- "I like using Node.js for web APIs"
- "My favorite framework is React"

### Ask Dobby Questions
- "What are my programming preferences?"
- "What do you remember about me?"
- "Find information about neural networks" (uses internet search)

### Internet Search
Add keywords like "search", "find", "what is", "latest" to trigger web search:
- "What is machine learning?"
- "Find latest news about AI"
- "Search for Python tutorials"

## 🏗️ Architecture

**Python Backend (AI/ML)**
- Neural network embeddings
- Semantic memory search
- Data processing

**Node.js Frontend (Web)**
- Express API server
- Web interface
- User interaction

**Data Storage**
- SQLite database (local, private)
- All data stays on your machine

## 🔒 Privacy

✅ All conversations stored locally  
✅ All memories in local database  
✅ Internet searches via DuckDuckGo (privacy-focused)  
✅ No data sent to external services  
✅ Neural network runs on your machine  

## 📚 API Endpoints

**POST /api/query**
```json
{
  "query": "your question here"
}
```

**POST /api/memory**
```json
{
  "content": "something to remember",
  "category": "preference",
  "importance": 8
}
```

**GET /api/health**  
**GET /api/info**

## 🛠️ Troubleshooting

**Port 3000 already in use?**
```bash
PORT=3001 npm start
```

**Python dependencies fail?**
```bash
pip3 install --user -r python/requirements.txt
```

**Reset database?**
```bash
rm data/dobby_memory.db
npm start
```

## 📖 More Information

- Full documentation: [README.md](README.md)
- Architecture details: [ARCHITECTURE.md](ARCHITECTURE.md)

## 🤝 Contributing

This is your personal AI assistant. Feel free to customize and extend it!

---

**Made with 🤖 Python + Node.js**
