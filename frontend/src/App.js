import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import QueryInterface from './components/QueryInterface';
import ResultPage from './components/ResultPage';

function App() {
  return (
    <Router>
      <div className="App">
        <div className="container">
          <div className="header">
            <h1>Natural Language Query App</h1>
            <p>Ask questions about your data in plain English</p>
          </div>
          
          <Routes>
            <Route path="/" element={<QueryInterface />} />
            <Route path="/results/:queryId" element={<ResultPage />} />
          </Routes>
        </div>
      </div>
    </Router>
  );
}

export default App;