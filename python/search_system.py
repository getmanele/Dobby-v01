"""
Dobby AI - Internet Search with Privacy
Handles web searches while protecting user privacy
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict
import json

class PrivateSearch:
    """
    Internet search with privacy protection
    Uses DuckDuckGo (privacy-focused) for searches
    """
    
    def __init__(self):
        self.search_engine = "https://html.duckduckgo.com/html/"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
    
    def search(self, query: str, num_results: int = 5) -> List[Dict[str, str]]:
        """
        Perform privacy-focused web search
        Returns list of search results with title, snippet, and URL
        """
        try:
            # Use DuckDuckGo for privacy
            params = {'q': query}
            response = requests.post(
                self.search_engine,
                data=params,
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code != 200:
                return [{"error": "Search failed"}]
            
            soup = BeautifulSoup(response.text, 'html.parser')
            results = []
            
            # Parse search results
            for result in soup.find_all('div', class_='result')[:num_results]:
                title_elem = result.find('a', class_='result__a')
                snippet_elem = result.find('a', class_='result__snippet')
                
                if title_elem:
                    results.append({
                        'title': title_elem.get_text(strip=True),
                        'url': title_elem.get('href', ''),
                        'snippet': snippet_elem.get_text(strip=True) if snippet_elem else ''
                    })
            
            return results
        
        except Exception as e:
            return [{"error": f"Search error: {str(e)}"}]
    
    def get_page_content(self, url: str) -> str:
        """
        Fetch and extract text content from a webpage
        """
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove scripts and styles
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text[:5000]  # Limit to 5000 characters
        
        except Exception as e:
            return f"Error fetching content: {str(e)}"

# Create singleton instance
private_search = PrivateSearch()
