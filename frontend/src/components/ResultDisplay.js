import React, { useState } from 'react';

const ResultDisplay = ({ 
  result, 
  isHistoryItem = false, 
  showSqlQuery = true, 
  onPageChange = null 
}) => {
  if (!result) return null;

  const renderSummary = () => (
    <div className="result-container">
      {!isHistoryItem && <h3>Query Result</h3>}
      {result.sql_query && showSqlQuery && (
        <div style={{ marginBottom: '15px' }}>
          <strong>SQL Query:</strong>
          <code style={{ 
            display: 'block', 
            background: '#f5f5f5', 
            padding: '10px', 
            margin: '5px 0',
            borderRadius: '4px',
            fontSize: '14px'
          }}>
            {result.sql_query}
          </code>
        </div>
      )}
      <div className="summary">
        {result.summary || result.response}
      </div>
      {result.total_rows !== undefined && (
        <p style={{ marginTop: '15px', color: '#666', fontSize: '14px' }}>
          Total rows: {result.total_rows}
        </p>
      )}
    </div>
  );

  const renderTable = () => {
    if (!result.table_data || result.table_data.length === 0) {
      return renderSummary();
    }

    const data = result.table_data;
    const columns = Object.keys(data[0]);
    const totalRows = result.total_rows || data.length;
    const pageSize = result.page_size || 50;
    const totalPages = Math.ceil(totalRows / pageSize);

    return (
      <div className="result-container">
        {!isHistoryItem && <h3>Query Results</h3>}
        
        {result.sql_query && showSqlQuery && (
          <div style={{ marginBottom: '15px' }}>
            <strong>SQL Query:</strong>
            <code style={{ 
              display: 'block', 
              background: '#f5f5f5', 
              padding: '10px', 
              margin: '5px 0',
              borderRadius: '4px',
              fontSize: '14px'
            }}>
              {result.sql_query}
            </code>
          </div>
        )}

        <div style={{ marginBottom: '15px', color: '#666' }}>
          Showing {data.length} of {totalRows} results
          {totalPages > 1 && ` (Page ${result.page || 1} of ${totalPages})`}
        </div>

        <div className="table-container">
          <table className="result-table">
            <thead>
              <tr>
                {columns.map(column => (
                  <th key={column}>{column}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((row, index) => (
                <tr key={index}>
                  {columns.map(column => (
                    <td key={column}>
                      {row[column] !== null ? String(row[column]) : 'NULL'}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {totalPages > 1 && !isHistoryItem && onPageChange && (
          <div className="pagination">
            <button 
              onClick={() => onPageChange(Math.max(1, (result.page || 1) - 1))}
              disabled={(result.page || 1) <= 1}
            >
              Previous
            </button>
            <span>Page {result.page || 1} of {totalPages}</span>
            <button 
              onClick={() => onPageChange(Math.min(totalPages, (result.page || 1) + 1))}
              disabled={(result.page || 1) >= totalPages}
            >
              Next
            </button>
          </div>
        )}
      </div>
    );
  };

  return result.result_type === 'table' ? renderTable() : renderSummary();
};

export default ResultDisplay;