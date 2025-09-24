import React, { useState } from 'react';
import LoadingSpinner from './LoadingSpinner';
import ResultDisplay from './ResultDisplay';
import ConversationHistory from './ConversationHistory';

const QueryInterface = () => {
  const [question, setQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [currentResult, setCurrentResult] = useState(null);
  const [error, setError] = useState(null);
  const [conversationId, setConversationId] = useState(null);
  const [conversationHistory, setConversationHistory] = useState([]);
  const [currentQueryId, setCurrentQueryId] = useState(null);
  

  const submitQuery = async () => {
    if (!question.trim()) return;
    
    const currentQuestion = question.trim();
    setIsLoading(true);
    setError(null);
    setCurrentResult(null);
    
    // Add question to conversation history immediately
    const newEntry = {
      question: currentQuestion,
      status: 'processing',
      timestamp: new Date().toLocaleTimeString()
    };
    
    setConversationHistory(prev => [...prev, newEntry]);
    
    try {
      const response = await fetch('/query', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question: currentQuestion,
          conversation_id: conversationId
        }),
      });
      
      if (!response.ok) {
        throw new Error('Failed to submit query');
      }
      
      const data = await response.json();
      setConversationId(data.conversation_id);
      setCurrentQueryId(data.query_id);
      
      // Clear input after successful submission
      setQuestion('');
      
      // Poll for results
      await pollForResults(data.query_id, conversationHistory.length);
      
    } catch (err) {
      setError(err.message);
      setIsLoading(false);
      
      // Update the conversation entry with error
      setConversationHistory(prev => 
        prev.map((entry, index) => 
          index === prev.length - 1 
            ? { ...entry, status: 'failed', error: err.message }
            : entry
        )
      );
    }
  };

  const pollForResults = async (queryId, entryIndex) => {
    const maxAttempts = 30; // 30 seconds max
    let attempts = 0;
    
    const poll = async () => {
      try {
        const response = await fetch(`/query/${queryId}`);
        if (!response.ok) {
          throw new Error('Failed to get results');
        }
        
        const result = await response.json();
        
        if (result.status === 'completed') {
          setCurrentResult(result);
          setIsLoading(false);
          
          // Update conversation history with completed result
          setConversationHistory(prev => 
            prev.map((entry, index) => 
              index === entryIndex 
                ? { 
                    ...entry, 
                    ...result, 
                    status: 'completed',
                    timestamp: new Date().toLocaleTimeString()
                  }
                : entry
            )
          );
          return;
        } else if (result.status === 'failed') {
          const errorMsg = result.error || 'Query failed';
          setError(errorMsg);
          setIsLoading(false);
          
          // Update conversation history with error
          setConversationHistory(prev => 
            prev.map((entry, index) => 
              index === entryIndex 
                ? { ...entry, status: 'failed', error: errorMsg }
                : entry
            )
          );
          return;
        }
        
        // Still processing
        attempts++;
        if (attempts < maxAttempts) {
          setTimeout(poll, 1000); // Poll every second
        } else {
          const timeoutMsg = 'Query timed out';
          setError(timeoutMsg);
          setIsLoading(false);
          
          // Update conversation history with timeout
          setConversationHistory(prev => 
            prev.map((entry, index) => 
              index === entryIndex 
                ? { ...entry, status: 'failed', error: timeoutMsg }
                : entry
            )
          );
        }
      } catch (err) {
        setError(err.message);
        setIsLoading(false);
        
        // Update conversation history with error
        setConversationHistory(prev => 
          prev.map((entry, index) => 
            index === entryIndex 
              ? { ...entry, status: 'failed', error: err.message }
              : entry
          )
        );
      }
    };
    
    poll();
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
      submitQuery();
    }
  };

  const clearConversation = () => {
    setConversationId(null);
    setCurrentResult(null);
    setCurrentQueryId(null);
    setError(null);
    setQuestion('');
    setConversationHistory([]);
  };


  const handlePageChange = async (newPage) => {
    console.log('handlePageChange called with:', { newPage, currentQueryId, isLoading });
    if (!currentQueryId) {
      console.log('No currentQueryId, aborting pagination');
      return;
    }
    
    console.log(`Requesting page ${newPage} for query ${currentQueryId}`);
    setError(null);
    
    try {
      const url = `/query/${currentQueryId}?page=${newPage}&page_size=50`;
      console.log('Fetching URL:', url);
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`Failed to get paginated results: ${response.status}`);
      }
      
      const result = await response.json();
      console.log('Pagination result:', result);
      if (result.status === 'completed') {
        setCurrentResult(result);
        
        // Also update the conversation history with the new page data
        setConversationHistory(prev => 
          prev.map(entry => 
            entry.query_id === currentQueryId 
              ? { ...entry, ...result }
              : entry
          )
        );
        
        console.log('Updated currentResult and conversation history with new page');
      } else {
        console.log('Result status is not completed:', result.status);
      }
    } catch (err) {
      console.error('Pagination error:', err);
      setError(err.message);
    }
  };

  return (
    <div className="query-interface">
      <div className="query-section">
        <textarea
          className="query-input"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Ask a question about your data..."
          disabled={isLoading}
          rows={3}
        />
        
        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          <button 
            className="submit-btn" 
            onClick={submitQuery}
            disabled={isLoading || !question.trim()}
          >
            {isLoading ? 'Processing...' : 'Submit Query'}
          </button>
          
          <button 
            className="submit-btn" 
            onClick={clearConversation}
            disabled={isLoading}
            style={{ backgroundColor: '#666' }}
          >
            New Conversation
          </button>
          
        </div>
      </div>

      {isLoading && <LoadingSpinner />}
      
      {error && (
        <div className="error">
          <strong>Error:</strong> {error}
        </div>
      )}
      
      {currentResult && <ResultDisplay result={currentResult} onPageChange={handlePageChange} />}
      
      {/* Conversation History - only show if there are conversations */}
      {conversationHistory.length > 0 && (
        <ConversationHistory 
          conversationHistory={conversationHistory}
          conversationId={conversationId}
        />
      )}
      
    </div>
  );
};

export default QueryInterface;