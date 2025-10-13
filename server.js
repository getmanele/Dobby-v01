/**
 * Dobby AI Server - Node.js/JavaScript
 * Provides REST API and web interface for the AI assistant
 * Uses Node.js for web server and user interaction
 */

const express = require('express');
const { spawn } = require('child_process');
const path = require('path');
const cors = require('cors');
require('dotenv').config();

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static('public'));

/**
 * Call Python AI backend
 * Node.js handles the web layer, Python handles AI processing
 */
function callPythonAI(command, args = []) {
  return new Promise((resolve, reject) => {
    const pythonProcess = spawn('python3', [
      path.join(__dirname, 'python', 'dobby_ai.py'),
      command,
      ...args
    ], {
      stdio: ['pipe', 'pipe', 'pipe'] // stdin, stdout, stderr
    });

    let dataString = '';
    let errorString = '';

    pythonProcess.stdout.on('data', (data) => {
      dataString += data.toString();
    });

    pythonProcess.stderr.on('data', (data) => {
      // Log warnings but don't include in error output
      const msg = data.toString();
      if (msg.includes('Warning:')) {
        console.log('[Python Warning]', msg.trim());
      } else {
        errorString += msg;
      }
    });

    pythonProcess.on('close', (code) => {
      if (code !== 0 && errorString) {
        reject(new Error(errorString || `Python process exited with code ${code}`));
      } else {
        try {
          const result = JSON.parse(dataString);
          resolve(result);
        } catch (e) {
          reject(new Error(`Failed to parse Python output: ${dataString.substring(0, 200)}`));
        }
      }
    });
  });
}

/**
 * API Endpoints
 */

// Health check
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', message: 'Dobby is ready!' });
});

// Process user query (main AI endpoint)
app.post('/api/query', async (req, res) => {
  try {
    const { query } = req.body;
    
    if (!query) {
      return res.status(400).json({ error: 'Query is required' });
    }

    console.log('Processing query:', query);
    const result = await callPythonAI('query', [query]);
    
    res.json(result);
  } catch (error) {
    console.error('Error processing query:', error);
    res.status(500).json({ error: error.message });
  }
});

// Add memory manually
app.post('/api/memory', async (req, res) => {
  try {
    const { content, category = 'general', importance = 5 } = req.body;
    
    if (!content) {
      return res.status(400).json({ error: 'Content is required' });
    }

    const result = await callPythonAI('add_memory', [content, category, importance.toString()]);
    res.json(result);
  } catch (error) {
    console.error('Error adding memory:', error);
    res.status(500).json({ error: error.message });
  }
});

// Get server info
app.get('/api/info', (req, res) => {
  res.json({
    name: 'Dobby AI Assistant',
    version: '0.1.0',
    architecture: {
      frontend: 'Node.js + JavaScript (Express)',
      backend: 'Python (AI/ML processing)',
      memory: 'Local SQLite (Privacy-focused)',
      search: 'DuckDuckGo (Privacy-focused)',
      embeddings: 'Sentence Transformers (Local neural network)'
    },
    features: [
      'Neural network-based memory',
      'Semantic search',
      'Privacy-focused internet search',
      'Local data storage',
      'Conversation context',
      'Learning from interactions'
    ]
  });
});

// Serve main page
app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// Error handling middleware
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({ error: 'Something went wrong!' });
});

// Start server
app.listen(PORT, () => {
  console.log(`🤖 Dobby AI Assistant is running on http://localhost:${PORT}`);
  console.log(`📊 Architecture: Node.js (Frontend) + Python (AI Backend)`);
  console.log(`🔒 Privacy: All data stored locally`);
});
