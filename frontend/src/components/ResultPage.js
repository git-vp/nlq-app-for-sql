import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import ResultDisplay from './ResultDisplay';
import LoadingSpinner from './LoadingSpinner';

const ResultPage = () => {
  const { queryId } = useParams();
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchResult = async () => {
      try {
        const response = await fetch(`/query/${queryId}`);
        if (!response.ok) {
          throw new Error('Failed to load result');
        }
        
        const data = await response.json();
        setResult(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchResult();
  }, [queryId]);

  if (loading) return <LoadingSpinner />;
  
  if (error) {
    return (
      <div className="error">
        <strong>Error:</strong> {error}
        <div style={{ marginTop: '15px' }}>
          <Link to="/">← Back to Query Interface</Link>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div style={{ marginBottom: '20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <h2>Shared Query Result</h2>
        <Link to="/">← Back to Query Interface</Link>
      </div>
      
      {result && (
        <div>
          <div style={{ marginBottom: '15px', padding: '10px', backgroundColor: '#f9f9f9', borderRadius: '4px' }}>
            <strong>Question:</strong> {result.question}
          </div>
          <ResultDisplay result={result} />
        </div>
      )}
    </div>
  );
};

export default ResultPage;