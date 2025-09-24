"""
OpenAI Service Factory - Runtime switching between OpenAI SDK and LangChain implementations
Supports switching between implementations via environment variables
"""

import os
import logging
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

logger = logging.getLogger(__name__)

class OpenAIService:
    def __init__(self):
        # Get the implementation type from environment variable
        # Valid values: 'sdk', 'langchain' (default: 'langchain')
        self.implementation_type = os.getenv('OPENAI_IMPLEMENTATION', 'langchain').lower()
        
        logger.info(f"🚀 Initializing OpenAI Service with implementation: {self.implementation_type}")
        
        # Import and initialize the appropriate service
        if self.implementation_type == 'sdk':
            from openai_service_sdk import OpenAIService as SDKService
            self._service = SDKService()
            logger.info("✅ OpenAI SDK implementation loaded")
        elif self.implementation_type == 'langchain':
            from openai_service_langchain import OpenAIService as LangChainService
            self._service = LangChainService()
            logger.info("✅ LangChain implementation loaded")
        else:
            logger.error(f"❌ Invalid OPENAI_IMPLEMENTATION: {self.implementation_type}")
            logger.error("   Valid options are: 'sdk', 'langchain'")
            raise ValueError(f"Invalid OPENAI_IMPLEMENTATION: {self.implementation_type}")
    
    async def process_query_with_history(
        self, 
        question: str, 
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Process a natural language question using the selected implementation
        
        Args:
            question: The user's natural language question
            conversation_history: Optional previous conversation history
            
        Returns:
            Dict containing the response, query results, and metadata
        """
        logger.info(f"🔄 Processing query using {self.implementation_type} implementation")
        return await self._service.process_query_with_history(question, conversation_history)
    
    def get_schema(self) -> Dict[str, Any]:
        """Get database schema information"""
        return self._service.get_schema()
    
    async def generate_summary(self, question: str, results: List[Dict[str, Any]]) -> str:
        """Generate a summary of query results (if supported by implementation)"""
        if hasattr(self._service, 'generate_summary'):
            return await self._service.generate_summary(question, results)
        else:
            logger.warning(f"⚠️ generate_summary not supported by {self.implementation_type} implementation")
            return "Summary generation not supported by current implementation"
    
    @property
    def current_implementation(self) -> str:
        """Get the current implementation type"""
        return self.implementation_type