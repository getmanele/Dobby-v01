"""
Dobby AI Core - Neural Network Memory System
This module handles AI memory, embeddings, and analysis
Uses Python for ML/AI capabilities
"""

import os
import json
import sqlite3
from datetime import datetime
import numpy as np
from typing import List, Dict, Any
import sys
import warnings

# Suppress warnings in stdout
warnings.filterwarnings('ignore')

# Check if ML libraries are available
try:
    from sentence_transformers import SentenceTransformer
    HAS_ML = True
except ImportError:
    HAS_ML = False
    # Print warning to stderr, not stdout
    print("Warning: sentence-transformers not installed. Using basic keyword matching.", file=sys.stderr)
    print("For full AI features, run: pip install torch transformers sentence-transformers", file=sys.stderr)

class DobbyMemory:
    """
    AI Memory System with neural network embeddings (when available)
    Stores and retrieves information with semantic understanding
    Falls back to keyword matching if ML libraries not available
    """
    
    def __init__(self, db_path=None):
        if db_path is None:
            # Determine absolute path relative to this file
            current_dir = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.dirname(current_dir)
            db_path = os.path.join(parent_dir, 'data', 'dobby_memory.db')
        
        self.db_path = db_path
        self.has_ml = HAS_ML
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        if HAS_ML:
            self.model = SentenceTransformer('all-MiniLM-L6-v2')  # Lightweight, runs locally
        else:
            self.model = None
            
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize SQLite database for local storage (privacy)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create memories table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                embedding BLOB,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                category TEXT,
                importance INTEGER DEFAULT 5
            )
        ''')
        
        # Create conversations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_message TEXT NOT NULL,
                ai_response TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                context_used TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _generate_embedding(self, content: str):
        """Generate embedding using neural network if available"""
        if self.has_ml and self.model:
            embedding = self.model.encode(content)
            return embedding.tobytes()
        return None
    
    def _basic_similarity(self, query: str, content: str) -> float:
        """Basic keyword-based similarity when ML not available"""
        query_words = set(query.lower().split())
        content_words = set(content.lower().split())
        
        if not query_words or not content_words:
            return 0.0
            
        intersection = query_words.intersection(content_words)
        union = query_words.union(content_words)
        
        return len(intersection) / len(union) if union else 0.0
    
    def add_memory(self, content: str, category: str = 'general', importance: int = 5):
        """
        Add new memory with neural network embedding (if available)
        """
        # Generate embedding using neural network (if available)
        embedding_blob = self._generate_embedding(content)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO memories (content, embedding, category, importance)
            VALUES (?, ?, ?, ?)
        ''', (content, embedding_blob, category, importance))
        conn.commit()
        conn.close()
        
        method = "neural network" if self.has_ml else "keyword-based"
        return {"status": "success", "message": f"Memory stored using {method} indexing"}
    
    def search_memories(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search memories using semantic similarity (neural network) or keyword matching
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, content, embedding, timestamp, category, importance FROM memories')
        
        results = []
        
        if self.has_ml and self.model:
            # Use neural network similarity
            query_embedding = self.model.encode(query)
            
            for row in cursor.fetchall():
                memory_id, content, embedding_blob, timestamp, category, importance = row
                
                if embedding_blob:
                    memory_embedding = np.frombuffer(embedding_blob, dtype=np.float32)
                    # Calculate cosine similarity
                    similarity = np.dot(query_embedding, memory_embedding) / (
                        np.linalg.norm(query_embedding) * np.linalg.norm(memory_embedding)
                    )
                else:
                    # Fallback to keyword matching
                    similarity = self._basic_similarity(query, content)
                
                results.append({
                    'id': memory_id,
                    'content': content,
                    'timestamp': timestamp,
                    'category': category,
                    'importance': importance,
                    'similarity': float(similarity)
                })
        else:
            # Use basic keyword matching
            for row in cursor.fetchall():
                memory_id, content, embedding_blob, timestamp, category, importance = row
                similarity = self._basic_similarity(query, content)
                
                results.append({
                    'id': memory_id,
                    'content': content,
                    'timestamp': timestamp,
                    'category': category,
                    'importance': importance,
                    'similarity': float(similarity)
                })
        
        conn.close()
        
        # Sort by similarity and return top k
        results.sort(key=lambda x: x['similarity'], reverse=True)
        return results[:top_k]
    
    def save_conversation(self, user_message: str, ai_response: str, context: List[str] = None):
        """Save conversation for learning and context"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO conversations (user_message, ai_response, context_used)
            VALUES (?, ?, ?)
        ''', (user_message, ai_response, json.dumps(context) if context else None))
        conn.commit()
        conn.close()
    
    def get_recent_conversations(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent conversations for context"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT user_message, ai_response, timestamp
            FROM conversations
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (limit,))
        
        results = [
            {
                'user_message': row[0],
                'ai_response': row[1],
                'timestamp': row[2]
            }
            for row in cursor.fetchall()
        ]
        
        conn.close()
        return results

# Create singleton instance
dobby_memory = DobbyMemory()
