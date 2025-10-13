"""
Dobby AI - Main Processing Core
Combines memory, search, and AI analysis
This is the Python AI brain
"""

import sys
import json
from memory_system import dobby_memory
from search_system import private_search

class DobbyAI:
    """
    Main AI processing system
    Analyzes queries, searches memory, and provides intelligent responses
    """
    
    def __init__(self):
        self.memory = dobby_memory
        self.search = private_search
    
    def process_query(self, user_input: str) -> dict:
        """
        Main processing pipeline:
        1. Analyze query
        2. Search memory for relevant context
        3. Perform internet search if needed
        4. Generate response
        5. Store interaction
        """
        
        # Step 1: Search relevant memories
        relevant_memories = self.memory.search_memories(user_input, top_k=3)
        
        # Step 2: Determine if internet search is needed
        search_keywords = ['search', 'find', 'look up', 'what is', 'who is', 'when', 
                          'where', 'how to', 'latest', 'news', 'current']
        needs_search = any(keyword in user_input.lower() for keyword in search_keywords)
        
        search_results = []
        if needs_search:
            search_results = self.search.search(user_input, num_results=3)
        
        # Step 3: Build response
        response = {
            'status': 'success',
            'user_input': user_input,
            'relevant_memories': relevant_memories,
            'search_results': search_results,
            'needs_search': needs_search,
            'analysis': self._analyze_context(user_input, relevant_memories, search_results)
        }
        
        # Step 4: Learn from this interaction (store as memory)
        self.memory.add_memory(user_input, category='user_query', importance=7)
        
        return response
    
    def _analyze_context(self, query: str, memories: list, search_results: list) -> str:
        """
        Analyze available context and generate insights
        """
        analysis = []
        
        if memories:
            analysis.append(f"Found {len(memories)} relevant memories from your history.")
            top_memory = memories[0]
            analysis.append(f"Most relevant: {top_memory['content'][:100]}...")
        
        if search_results:
            analysis.append(f"Found {len(search_results)} internet sources.")
            if search_results and 'title' in search_results[0]:
                analysis.append(f"Top result: {search_results[0]['title']}")
        
        return " ".join(analysis) if analysis else "Processing your query..."
    
    def add_memory(self, content: str, category: str = 'general', importance: int = 5):
        """Add new memory"""
        return self.memory.add_memory(content, category, importance)
    
    def save_conversation(self, user_message: str, ai_response: str):
        """Save conversation"""
        self.memory.save_conversation(user_message, ai_response)

# CLI interface for testing
def main():
    if len(sys.argv) < 2:
        print(json.dumps({'error': 'No command provided'}))
        return
    
    command = sys.argv[1]
    dobby = DobbyAI()
    
    if command == 'query':
        if len(sys.argv) < 3:
            print(json.dumps({'error': 'No query provided'}))
            return
        query = sys.argv[2]
        result = dobby.process_query(query)
        print(json.dumps(result, indent=2))
    
    elif command == 'add_memory':
        if len(sys.argv) < 3:
            print(json.dumps({'error': 'No content provided'}))
            return
        content = sys.argv[2]
        category = sys.argv[3] if len(sys.argv) > 3 else 'general'
        result = dobby.add_memory(content, category)
        print(json.dumps(result, indent=2))
    
    else:
        print(json.dumps({'error': f'Unknown command: {command}'}))

if __name__ == '__main__':
    main()
