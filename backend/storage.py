"""
Persistent storage for query results and conversation history
"""

import json
import os
from typing import Dict, Any, List
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class PersistentStorage:
    def __init__(self, storage_dir: str = "storage"):
        self.storage_dir = storage_dir
        self.queries_file = os.path.join(storage_dir, "queries.json")
        self.conversations_file = os.path.join(storage_dir, "conversations.json")
        
        # Create storage directory if it doesn't exist
        os.makedirs(storage_dir, exist_ok=True)
        
        # Initialize storage
        self._query_store = self._load_queries()
        self._conversation_store = self._load_conversations()
        
        logger.info(f"💾 Initialized persistent storage with {len(self._query_store)} queries and {len(self._conversation_store)} conversations")
    
    def _load_queries(self) -> Dict[str, Dict[str, Any]]:
        """Load query store from disk"""
        try:
            if os.path.exists(self.queries_file):
                with open(self.queries_file, 'r') as f:
                    data = json.load(f)
                    # Clean up old queries (older than 24 hours)
                    cutoff_time = datetime.now() - timedelta(hours=24)
                    cleaned_data = {}
                    for query_id, query_data in data.items():
                        try:
                            created_at = datetime.fromisoformat(query_data.get('created_at', ''))
                            if created_at > cutoff_time:
                                cleaned_data[query_id] = query_data
                        except:
                            # Keep if we can't parse the date
                            cleaned_data[query_id] = query_data
                    return cleaned_data
            return {}
        except Exception as e:
            logger.error(f"Error loading queries: {e}")
            return {}
    
    def _load_conversations(self) -> Dict[str, List[Dict[str, Any]]]:
        """Load conversation store from disk"""
        try:
            if os.path.exists(self.conversations_file):
                with open(self.conversations_file, 'r') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            logger.error(f"Error loading conversations: {e}")
            return {}
    
    def _save_queries(self):
        """Save query store to disk"""
        try:
            with open(self.queries_file, 'w') as f:
                json.dump(self._query_store, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving queries: {e}")
    
    def _save_conversations(self):
        """Save conversation store to disk"""
        try:
            with open(self.conversations_file, 'w') as f:
                json.dump(self._conversation_store, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving conversations: {e}")
    
    # Query store methods
    def get_query(self, query_id: str) -> Dict[str, Any]:
        """Get query by ID"""
        return self._query_store.get(query_id)
    
    def set_query(self, query_id: str, query_data: Dict[str, Any]):
        """Set query data"""
        self._query_store[query_id] = query_data
        self._save_queries()
    
    def update_query(self, query_id: str, update_data: Dict[str, Any]):
        """Update existing query"""
        if query_id in self._query_store:
            self._query_store[query_id].update(update_data)
            self._save_queries()
    
    # Conversation store methods
    def get_conversation(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Get conversation history"""
        return self._conversation_store.get(conversation_id, [])
    
    def set_conversation(self, conversation_id: str, conversation_history: List[Dict[str, Any]]):
        """Set conversation history"""
        self._conversation_store[conversation_id] = conversation_history
        self._save_conversations()
    
    # Utility methods
    def get_all_queries(self) -> Dict[str, Dict[str, Any]]:
        """Get all queries"""
        return self._query_store.copy()
    
    def get_all_conversations(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get all conversations"""
        return self._conversation_store.copy()
    
    def cleanup_old_data(self, hours: int = 24):
        """Clean up old queries and conversations"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        # Clean queries
        old_queries = []
        for query_id, query_data in self._query_store.items():
            try:
                created_at = datetime.fromisoformat(query_data.get('created_at', ''))
                if created_at < cutoff_time:
                    old_queries.append(query_id)
            except:
                continue
        
        for query_id in old_queries:
            del self._query_store[query_id]
        
        # Clean conversations (keep conversations that have recent queries)
        active_conversation_ids = set()
        for query_data in self._query_store.values():
            if 'conversation_id' in query_data:
                active_conversation_ids.add(query_data['conversation_id'])
        
        old_conversations = []
        for conv_id in self._conversation_store.keys():
            if conv_id not in active_conversation_ids:
                old_conversations.append(conv_id)
        
        for conv_id in old_conversations:
            del self._conversation_store[conv_id]
        
        if old_queries or old_conversations:
            logger.info(f"🧹 Cleaned up {len(old_queries)} old queries and {len(old_conversations)} old conversations")
            self._save_queries()
            self._save_conversations()

# Global storage instance
storage = PersistentStorage()