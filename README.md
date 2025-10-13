# Dobby-v01 🤖

Your personal AI assistant with neural network memory, internet access, and complete privacy.

## Overview

Dobby is an intelligent AI assistant that:
- 🧠 **Learns and remembers** using neural network embeddings
- 🔍 **Searches the internet** while protecting your privacy
- 🔒 **Stores all data locally** on your machine
- 💬 **Understands context** from past conversations
- 🎯 **Provides intelligent suggestions** based on semantic analysis

## Architecture

Dobby uses a hybrid architecture combining the best of both worlds:

### **Python Backend** 🐍
**Why Python?**
- Advanced AI/ML libraries (transformers, sentence-transformers)
- Neural network processing and embeddings
- Semantic search and analysis
- Data processing and memory management

**Components:**
- `memory_system.py` - Neural network-based memory with embeddings
- `search_system.py` - Privacy-focused internet search
- `dobby_ai.py` - Main AI processing core

### **Node.js Frontend** 🟢
**Why Node.js/JavaScript?**
- Fast, efficient web server
- Real-time user interaction
- API development
- Easy frontend integration

**Components:**
- `server.js` - Express API server
- `public/index.html` - Web interface

## Features

- ✅ **Neural Network Memory**: Uses sentence transformers for semantic understanding
- ✅ **Privacy-First**: All data stored locally in SQLite database
- ✅ **Internet Search**: DuckDuckGo integration for private web searches
- ✅ **Context Awareness**: Remembers conversations and learns over time
- ✅ **Semantic Search**: Finds relevant memories based on meaning, not just keywords
- ✅ **Local Processing**: No data sent to external AI services

## Installation

### Prerequisites

- **Node.js** (v16 or higher)
- **Python** (v3.8 or higher)
- **pip** (Python package manager)

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone https://github.com/getmanele/Dobby-v01.git
   cd Dobby-v01
   ```

2. **Install dependencies**
   ```bash
   # Install Node.js dependencies
   npm install

   # Install Python dependencies
   cd python
   pip install -r requirements.txt
   cd ..
   ```

   Or use the setup script:
   ```bash
   npm run setup
   ```

3. **Configure environment** (optional)
   ```bash
   cp .env.example .env
   # Edit .env if needed
   ```

4. **Start the server**
   ```bash
   npm start
   ```

5. **Open your browser**
   ```
   http://localhost:3000
   ```

## Usage

### Web Interface

1. Open `http://localhost:3000` in your browser
2. Type your message in the input field
3. Dobby will:
   - Search its memory for relevant context
   - Perform internet searches if needed
   - Provide intelligent responses
   - Learn from the interaction

### Example Queries

- "Remember that I prefer Python for AI projects"
- "What is machine learning?"
- "Find latest news about neural networks"
- "Tell me what you remember about my preferences"

### API Endpoints

#### POST `/api/query`
Process a user query
```javascript
{
  "query": "What is neural network?"
}
```

#### POST `/api/memory`
Manually add a memory
```javascript
{
  "content": "User prefers Python for ML",
  "category": "preference",
  "importance": 8
}
```

#### GET `/api/info`
Get system information

#### GET `/api/health`
Health check

## Project Structure

```
Dobby-v01/
├── python/                      # Python AI Backend
│   ├── dobby_ai.py             # Main AI core
│   ├── memory_system.py        # Neural network memory
│   ├── search_system.py        # Privacy-focused search
│   └── requirements.txt        # Python dependencies
├── public/                      # Frontend
│   └── index.html              # Web interface
├── data/                        # Local data storage
│   ├── memory/                 # Memory files
│   └── conversations/          # Conversation history
├── server.js                    # Node.js API server
├── package.json                # Node.js dependencies
├── .env.example                # Environment template
├── .gitignore                  # Git ignore rules
└── README.md                   # This file
```

## Technology Stack

### AI & Machine Learning (Python)
- **sentence-transformers**: Neural network embeddings
- **transformers**: State-of-the-art NLP models
- **torch**: Deep learning framework
- **numpy**: Numerical computing

### Web Server (Node.js)
- **express**: Web framework
- **axios**: HTTP client
- **cors**: Cross-origin resource sharing

### Data Storage
- **SQLite**: Local database for privacy
- **JSON**: Configuration and logs

### Privacy & Security
- **DuckDuckGo**: Privacy-focused search engine
- **Local Storage**: All data stays on your machine
- **No External APIs**: Optional, not required

## Privacy & Security

🔒 **Your data is completely private:**

- ✅ All conversations stored locally
- ✅ All memories stored in local SQLite database
- ✅ Internet searches through privacy-focused DuckDuckGo
- ✅ No data sent to external AI services (unless you add API keys)
- ✅ Neural network runs locally on your machine

## Development

### Run in development mode
```bash
npm run dev
```

### Test Python backend directly
```bash
cd python
python3 dobby_ai.py query "test query"
python3 dobby_ai.py add_memory "test memory" "test_category"
```

## Troubleshooting

### Python dependencies fail to install
- Make sure you have Python 3.8+ installed
- Try installing with: `pip3 install -r python/requirements.txt`
- On macOS: `brew install python`

### Node.js server won't start
- Check if port 3000 is available
- Set custom port: `PORT=3001 npm start`

### Memory/database errors
- Delete `data/dobby_memory.db` to reset
- Recreate data directories: `mkdir -p data/memory data/conversations`

## Roadmap

- [ ] Voice interface
- [ ] Multi-language support
- [ ] Enhanced context understanding
- [ ] Plugin system
- [ ] Mobile app
- [ ] Advanced visualization of memories

## Contributing

Contributions are welcome! Please feel free to submit pull requests.

## License

MIT License - feel free to use and modify as needed.

## Questions?

This is your personal AI assistant. Experiment, customize, and make it your own!

---

**Made with 🤖 by combining Python's AI power with Node.js's web capabilities**
