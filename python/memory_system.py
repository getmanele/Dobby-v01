"""
Dobby AI Core - Neural Network Memory System
This module handles AI memory, embeddings, and analysis
Uses Python for ML/AI capabilities
"""

import os
import json
import sqlite3
from datetime import datetime
from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List, Dict, Any

class DobbyMemory:
    """
    AI Memory System with neural network embeddings
    Stores and retrieves information with semantic understanding
    """
    
    def __init__(self, db_path='../data/dobby_memory.db'):
        self.db_path = db_path
        self.model = SentenceTransformer('all-MiniLM-L6-v2')  # Lightweight, runs locally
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
                embedding BLOB NOT NULL,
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
    
    def add_memory(self, content: str, category: str = 'general', importance: int = 5):
        """
        Add new memory with neural network embedding
        """
        # Generate embedding using neural network
        embedding = self.model.encode(content)
        embedding_blob = embedding.tobytes()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO memories (content, embedding, category, importance)
            VALUES (?, ?, ?, ?)
        ''', (content, embedding_blob, category, importance))
        conn.commit()
        conn.close()
        
        return {"status": "success", "message": "Memory stored"}
    
    def search_memories(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search memories using semantic similarity (neural network)
        """
        # Encode query
        query_embedding = self.model.encode(query)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, content, embedding, timestamp, category, importance FROM memories')
        
        results = []
        for row in cursor.fetchall():
            memory_id, content, embedding_blob, timestamp, category, importance = row
            memory_embedding = np.frombuffer(embedding_blob, dtype=np.float32)
            
            # Calculate cosine similarity
            similarity = np.dot(query_embedding, memory_embedding) / (
                np.linalg.norm(query_embedding) * np.linalg.norm(memory_embedding)
            )
            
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
