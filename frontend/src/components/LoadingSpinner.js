import React from 'react';

const LoadingSpinner = () => {
  return (
    <div className="loading">
      <div className="spinner"></div>
      <span>Processing your query...</span>
    </div>
  );
};

export default LoadingSpinner;