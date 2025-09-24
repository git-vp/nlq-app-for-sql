import React from 'react';
import ResultDisplay from './ResultDisplay';

const ConversationHistory = ({ conversationHistory, conversationId }) => {
  if (!conversationHistory || conversationHistory.length === 0) {
    return (
      <div className="conversation-container">
        <h3>💬 Conversation History</h3>
        <div className="empty-conversation">
          <p>🌟 Start your conversation by asking a question above!</p>
          <p>Your questions and answers will appear here.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="conversation-container">
      <div className="conversation-header">
        <h3>💬 Conversation History</h3>
        <div className="conversation-info">
          <span>{conversationHistory.length} message{conversationHistory.length !== 1 ? 's' : ''}</span>
          {conversationId && (
            <span className="conversation-id">
              ID: {conversationId.slice(0, 8)}...
            </span>
          )}
        </div>
      </div>
      
      <div className="conversation-messages">
        {conversationHistory.map((entry, index) => (
          <div key={index} className="conversation-entry">
            {/* User Question */}
            <div className="message user-message">
              <div className="message-header">
                <span className="message-role">👤 You</span>
                <span className="message-time">{entry.timestamp}</span>
              </div>
              <div className="message-content">
                {entry.question}
              </div>
            </div>

            {/* Assistant Response */}
            <div className="message assistant-message">
              <div className="message-header">
                <span className="message-role">🤖 Assistant</span>
                <span className="message-status">
                  {entry.status === 'completed' ? '✅' : entry.status === 'failed' ? '❌' : '⏳'}
                </span>
              </div>
              <div className="message-content">
                {entry.status === 'failed' ? (
                  <div className="error-message">
                    ❌ <strong>Error:</strong> {entry.error}
                  </div>
                ) : entry.status === 'processing' ? (
                  <div className="processing-message">
                    ⏳ Processing your question...
                  </div>
                ) : (
                  <ResultDisplay 
                    result={entry} 
                    isHistoryItem={true}
                    showSqlQuery={false}
                  />
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default ConversationHistory;